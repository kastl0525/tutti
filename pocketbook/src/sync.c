#include <inkview.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <dirent.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>
#include <curl/curl.h>
#include "sync.h"
#include "../include/marsch.h"

typedef struct {
    char *data;
    size_t size;
} HttpBuffer;

static size_t write_buffer(void *ptr, size_t size, size_t nmemb, HttpBuffer *buf) {
    size_t new_size = buf->size + size * nmemb;
    char *tmp = realloc(buf->data, new_size + 1);
    if (!tmp) return 0;
    buf->data = tmp;
    memcpy(buf->data + buf->size, ptr, size * nmemb);
    buf->size = new_size;
    buf->data[new_size] = '\0';
    return size * nmemb;
}

static size_t write_file(void *ptr, size_t size, size_t nmemb, FILE *f) {
    return fwrite(ptr, size, nmemb, f);
}

static int file_exists(const char *path) {
    struct stat st;
    return stat(path, &st) == 0;
}

/* Ordner rekursiv anlegen */
static void mkdirs(const char *path) {
    char tmp[SYNC_MAX_PATH];
    strncpy(tmp, path, sizeof(tmp)-1);
    tmp[sizeof(tmp)-1] = '\0';
    int i;
    for (i=1; tmp[i]; i++) {
        if (tmp[i]=='/') {
            tmp[i]='\0';
            mkdir(tmp, 0755);
            tmp[i]='/';
        }
    }
    mkdir(tmp, 0755);
}

static int parse_field(const char *json, const char *key, char *out, int out_size) {
    char search[128];
    snprintf(search, sizeof(search), "\"%s\":", key);
    const char *p = strstr(json, search);
    if (!p) return 0;
    p += strlen(search);
    while (*p==' ') p++;
    if (*p=='"') {
        p++;
        int i=0;
        while (*p&&*p!='"'&&i<out_size-1) out[i++]=*p++;
        out[i]='\0';
        return 1;
    }
    return 0;
}

static int parse_file_list(const char *json, SyncFileList *list) {
    list->count=0;
    const char *p=json;
    while ((p=strstr(p,"\"buch\""))!=NULL&&list->count<SYNC_MAX_FILES) {
        const char *obj_start=p;
        while (obj_start>json&&*obj_start!='{') obj_start--;
        const char *obj_end=p;
        int depth=0;
        while (*obj_end) {
            if (*obj_end=='{') depth++;
            if (*obj_end=='}') { depth--; if (depth<=0) { obj_end++; break; } }
            obj_end++;
        }
        int len=obj_end-obj_start;
        char *obj=malloc(len+1);
        if (!obj) break;
        strncpy(obj,obj_start,len);
        obj[len]='\0';
        SyncFile *f=&list->files[list->count];
        parse_field(obj,"buch",  f->buch,  sizeof(f->buch));
        parse_field(obj,"marsch",f->marsch,sizeof(f->marsch));
        parse_field(obj,"datei", f->datei, sizeof(f->datei));
        parse_field(obj,"hash",  f->hash,  sizeof(f->hash));
        free(obj);
        if (f->buch[0]&&f->marsch[0]&&f->datei[0])
            list->count++;
        p=obj_end;
    }
    return list->count;
}

#define TUTTI_UDP_PASSIVE_PORT 5001
#define TUTTI_UDP_FIND_PORT    5003

/* Passiv: wartet auf TUTTI-Broadcast vom Server (funktioniert auf regulärem WLAN).
   Timeout tv_sec Sekunden. */
static int _passive_discover(char *ip_out, int ip_out_len, int tv_sec) {
    int sock = socket(AF_INET, SOCK_DGRAM, 0);
    if (sock < 0) return 0;
    struct timeval tv = {tv_sec, 0};
    setsockopt(sock, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));
    int reuse = 1;
    setsockopt(sock, SOL_SOCKET, SO_REUSEADDR, &reuse, sizeof(reuse));
    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family      = AF_INET;
    addr.sin_port        = htons(TUTTI_UDP_PASSIVE_PORT);
    addr.sin_addr.s_addr = INADDR_ANY;
    if (bind(sock, (struct sockaddr *)&addr, sizeof(addr)) < 0) { close(sock); return 0; }
    char buf[32];
    struct sockaddr_in sender;
    socklen_t slen = sizeof(sender);
    ssize_t n = recvfrom(sock, buf, sizeof(buf)-1, 0, (struct sockaddr *)&sender, &slen);
    close(sock);
    if (n < 6) return 0;
    buf[n] = '\0';
    if (strncmp(buf, "TUTTI:", 6) != 0) return 0;
    strncpy(ip_out, inet_ntoa(sender.sin_addr), ip_out_len - 1);
    ip_out[ip_out_len - 1] = '\0';
    return 1;
}

/* Aktiv: sendet TUTTIFIND als Broadcast, wartet auf Unicast-Antwort vom Server.
   Funktioniert auf Android-Hotspots wo Server→Client-Broadcasts blockiert sind. */
static int _active_discover(char *ip_out, int ip_out_len, int tv_sec) {
    int sock = socket(AF_INET, SOCK_DGRAM, 0);
    if (sock < 0) return 0;
    int bc = 1;
    setsockopt(sock, SOL_SOCKET, SO_BROADCAST, &bc, sizeof(bc));
    struct timeval tv = {tv_sec, 0};
    setsockopt(sock, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));

    struct sockaddr_in dest;
    memset(&dest, 0, sizeof(dest));
    dest.sin_family      = AF_INET;
    dest.sin_port        = htons(TUTTI_UDP_FIND_PORT);
    dest.sin_addr.s_addr = INADDR_BROADCAST;
    if (sendto(sock, "TUTTIFIND", 9, 0, (struct sockaddr *)&dest, sizeof(dest)) < 0) {
        close(sock);
        return 0;
    }

    char buf[32];
    struct sockaddr_in sender;
    socklen_t slen = sizeof(sender);
    ssize_t n = recvfrom(sock, buf, sizeof(buf)-1, 0, (struct sockaddr *)&sender, &slen);
    close(sock);
    if (n < 6) return 0;
    buf[n] = '\0';
    if (strncmp(buf, "TUTTI:", 6) != 0) return 0;
    strncpy(ip_out, inet_ntoa(sender.sin_addr), ip_out_len - 1);
    ip_out[ip_out_len - 1] = '\0';
    return 1;
}

/* Kombinierte Discovery: erst passiv (reguläres WLAN), dann aktiv (Hotspot).
   Gesamt-Timeout ca. 12 Sekunden. */
int discover_server(char *ip_out, int ip_out_len) {
    /* Kurzer passiver Versuch — wenn Server gerade gesendet hat, sofort fertig */
    if (_passive_discover(ip_out, ip_out_len, 2)) return 1;
    /* Aktive Discovery: PocketBook fragt, Server antwortet per Unicast */
    int i;
    for (i = 0; i < 3; i++) {
        if (_active_discover(ip_out, ip_out_len, 2)) return 1;
        /* Noch ein passiver Versuch zwischen den aktiven */
        if (_passive_discover(ip_out, ip_out_len, 1)) return 1;
    }
    return 0;
}

static void build_device_id(char *out, int size) {
    char *serial    = GetSerialNumber();
    char *model     = GetDeviceModel();
    char *devicekey = GetDeviceKey();
    if (serial && strlen(serial) > 0)
        snprintf(out, size, "%s", serial);
    else if (devicekey && strlen(devicekey) > 0)
        snprintf(out, size, "%s", devicekey);
    else if (model && strlen(model) > 0)
        snprintf(out, size, "%s_reg", model);
    else
        snprintf(out, size, "PB_unknown");
}

SyncResult sync_start(const char *server_ip, int port,
                      const char *instrument,
                      const char *local_base,
                      SyncProgressCb progress_cb,
                      int *downloaded, int *skipped) {
    *downloaded=0; *skipped=0;

    /* WLAN verbinden */
    if (GetNetState()!=NET_CONNECTED) {
        int r=NetConnect(NULL);
        if (r<0) return SYNC_NO_NETWORK;
    }

    CURL *curl=curl_easy_init();
    if (!curl) return SYNC_SERVER_ERROR;

    char device_id[64];
    build_device_id(device_id, sizeof(device_id));
    char *enc_device = curl_easy_escape(curl, device_id, 0);

    /* Dateiliste holen */
    char url[512];
    snprintf(url,sizeof(url),"http://%s:%d/api/list/%s?device=%s",
             server_ip,port,instrument,enc_device?enc_device:device_id);

    HttpBuffer buf={0};
    buf.data=malloc(1); buf.size=0;

    curl_easy_setopt(curl,CURLOPT_URL,url);
    curl_easy_setopt(curl,CURLOPT_WRITEFUNCTION,write_buffer);
    curl_easy_setopt(curl,CURLOPT_WRITEDATA,&buf);
    curl_easy_setopt(curl,CURLOPT_TIMEOUT,10L);

    CURLcode res=curl_easy_perform(curl);
    if (res!=CURLE_OK) {
        free(buf.data); if (enc_device) curl_free(enc_device); curl_easy_cleanup(curl);
        return SYNC_SERVER_ERROR;
    }

    SyncFileList *list=malloc(sizeof(SyncFileList));
    if (!list) { free(buf.data); if (enc_device) curl_free(enc_device); curl_easy_cleanup(curl); return SYNC_SERVER_ERROR; }

    parse_file_list(buf.data,list);
    free(buf.data);

    if (list->count==0) {
        free(list); if (enc_device) curl_free(enc_device); curl_easy_cleanup(curl);
        return SYNC_OK;
    }

    int i;
    for (i=0; i<list->count; i++) {
        SyncFile *f=&list->files[i];

        /* Neue Struktur: local_base/instrument/buch/marsch/datei */
        char local_path[SYNC_MAX_PATH];
        snprintf(local_path,sizeof(local_path),"%s/%s/%s/%s/%s",
                 local_base,instrument,f->buch,f->marsch,f->datei);

        /* Ordner rekursiv anlegen */
        char dir[SYNC_MAX_PATH];
        snprintf(dir,sizeof(dir),"%s/%s/%s/%s",
                 local_base,instrument,f->buch,f->marsch);
        mkdirs(dir);

        if (progress_cb)
            progress_cb(i+1,list->count,f->datei);

        if (file_exists(local_path)) {
            /* Hash vergleichen - neu laden wenn veraendert */
            int needs_download = 0;
            char hash_path[SYNC_MAX_PATH];
            snprintf(hash_path, sizeof(hash_path), "%s.hash", local_path);
            FILE *hf = fopen(hash_path, "r");
            if (hf) {
                char stored_hash[64] = "";
                if (fgets(stored_hash, sizeof(stored_hash), hf)) {
                    int len = strlen(stored_hash);
                    while (len>0&&(stored_hash[len-1]=='\n'||stored_hash[len-1]=='\r')) stored_hash[--len]='\0';
                    if (strcmp(stored_hash, f->hash) != 0)
                        needs_download = 1;
                } else {
                    needs_download = 1;
                }
                fclose(hf);
            } else {
                needs_download = 1;
            }
            if (!needs_download) { (*skipped)++; continue; }
        }

        /* URL enkodieren */
        char *enc_buch   = curl_easy_escape(curl, f->buch,   0);
        char *enc_marsch = curl_easy_escape(curl, f->marsch, 0);
        char *enc_datei  = curl_easy_escape(curl, f->datei,  0);
        snprintf(url,sizeof(url),"http://%s:%d/api/file/%s/%s/%s/%s?device=%s",
                 server_ip,port,instrument,
                 enc_buch   ? enc_buch   : f->buch,
                 enc_marsch ? enc_marsch : f->marsch,
                 enc_datei  ? enc_datei  : f->datei,
                 enc_device ? enc_device : device_id);
        if (enc_buch)   curl_free(enc_buch);
        if (enc_marsch) curl_free(enc_marsch);
        if (enc_datei)  curl_free(enc_datei);

        FILE *fp=fopen(local_path,"wb");
        if (!fp) continue;

        curl_easy_setopt(curl,CURLOPT_URL,url);
        curl_easy_setopt(curl,CURLOPT_WRITEFUNCTION,write_file);
        curl_easy_setopt(curl,CURLOPT_WRITEDATA,fp);
        curl_easy_setopt(curl,CURLOPT_TIMEOUT,30L);
        curl_easy_setopt(curl,CURLOPT_HTTPGET,1L);

        res=curl_easy_perform(curl);
        fclose(fp);

        if (res==CURLE_OK) {
            long http_code = 0;
            curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &http_code);
            if (http_code >= 200 && http_code < 300) {
                (*downloaded)++;
                /* Hash speichern fuer naechsten Sync */
                if (f->hash[0]) {
                    char hash_path[SYNC_MAX_PATH];
                    snprintf(hash_path, sizeof(hash_path), "%s.hash", local_path);
                    FILE *hf = fopen(hash_path, "w");
                    if (hf) { fputs(f->hash, hf); fclose(hf); }
                }
            } else {
                remove(local_path);
            }
        } else {
            remove(local_path);
        }
    }

    /* ── Reihenfolge-Dateien pro Buch herunterladen ── */
    /* Alle Buecher sammeln die wir haben */
    /* static: 512 KB auf dem Stack wäre zu viel für ARM-Embedded */
    static char seen_bucher[SYNC_MAX_FILES][SYNC_MAX_PATH];
    int buch_count = 0, bi;
    for (i = 0; i < list->count; i++) {
        int found = 0;
        for (bi = 0; bi < buch_count; bi++)
            if (strcmp(seen_bucher[bi], list->files[i].buch)==0) { found=1; break; }
        if (!found && buch_count < SYNC_MAX_FILES)
            strncpy(seen_bucher[buch_count++], list->files[i].buch, SYNC_MAX_PATH-1);
    }
    for (bi = 0; bi < buch_count; bi++) {
        char *enc_instr = curl_easy_escape(curl, instrument, 0);
        char *enc_buch  = curl_easy_escape(curl, seen_bucher[bi], 0);
        snprintf(url, sizeof(url), "http://%s:%d/api/order/%s/%s",
                 server_ip, port,
                 enc_instr ? enc_instr : instrument,
                 enc_buch  ? enc_buch  : seen_bucher[bi]);
        if (enc_instr) curl_free(enc_instr);
        if (enc_buch)  curl_free(enc_buch);

        HttpBuffer obuf = {malloc(1), 0};
        curl_easy_setopt(curl, CURLOPT_URL, url);
        curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, write_buffer);
        curl_easy_setopt(curl, CURLOPT_WRITEDATA, &obuf);
        curl_easy_setopt(curl, CURLOPT_HTTPGET, 1L);
        curl_easy_setopt(curl, CURLOPT_TIMEOUT, 10L);
        if (curl_easy_perform(curl) == CURLE_OK && obuf.data) {
            /* order.txt im Buch-Ordner speichern */
            char order_dir[SYNC_MAX_PATH];
            snprintf(order_dir, sizeof(order_dir), "%s/%s/%s",
                     local_base, instrument, seen_bucher[bi]);
            mkdirs(order_dir);
            char order_path[SYNC_MAX_PATH];
            snprintf(order_path, sizeof(order_path), "%s/order.txt", order_dir);
            /* JSON parsen: {"marsche":[...], "anzeigenummern":{...}} */
            FILE *of = fopen(order_path, "w");
            char labels_path[SYNC_MAX_PATH];
            snprintf(labels_path, sizeof(labels_path), "%s/labels.txt", order_dir);
            FILE *lf = fopen(labels_path, "w");
            if (of) {
                const char *p = obuf.data;
                p = strstr(p, "[");
                while (p && *p) {
                    p = strchr(p, '"');
                    if (!p) break;
                    p++;
                    const char *end = strchr(p, '"');
                    if (!end) break;
                    int len = end - p;
                    if (len > 0 && len < SYNC_MAX_PATH) {
                        char marsch_name[SYNC_MAX_PATH];
                        strncpy(marsch_name, p, len);
                        marsch_name[len] = '\0';
                        fwrite(marsch_name, 1, len, of);
                        fwrite("\n", 1, 1, of);
                        /* Anzeigenummer aus anzeigenummern-Objekt lesen */
                        if (lf) {
                            char search[SYNC_MAX_PATH+16];
                            snprintf(search, sizeof(search), "\"%s\":\"", marsch_name);
                            const char *ap = strstr(obuf.data, search);
                            if (ap) {
                                ap += strlen(search);
                                const char *aend = strchr(ap, '"');
                                if (aend && aend>ap) {
                                    fwrite(ap, 1, aend-ap, lf);
                                }
                            }
                            fwrite("\n", 1, 1, lf);
                        }
                    }
                    p = end + 1;
                    while (*p && *p != ',' && *p != ']') p++;
                    if (*p == ']') break;
                }
                fclose(of);
            }
            if (lf) fclose(lf);
        }
        if (obuf.data) free(obuf.data);
    }

    /* ── Lokale Dateien gegen Server-Liste abgleichen ── */
    /* Instrument-Ordner lokal scannen */
    char instr_local[SYNC_MAX_PATH];
    snprintf(instr_local,sizeof(instr_local),"%s/%s",local_base,instrument);

    DIR *buch_dir=opendir(instr_local);
    if (buch_dir) {
        struct dirent *buch_entry;
        while ((buch_entry=readdir(buch_dir))!=NULL) {
            if (buch_entry->d_name[0]=='.') continue;
            char buch_path[SYNC_MAX_PATH];
            snprintf(buch_path,sizeof(buch_path),"%s/%s",instr_local,buch_entry->d_name);
            struct stat bst;
            if (stat(buch_path,&bst)!=0||!S_ISDIR(bst.st_mode)) continue;

            DIR *marsch_dir=opendir(buch_path);
            if (!marsch_dir) continue;
            struct dirent *marsch_entry;
            while ((marsch_entry=readdir(marsch_dir))!=NULL) {
                if (marsch_entry->d_name[0]=='.') continue;
                char marsch_path[SYNC_MAX_PATH];
                snprintf(marsch_path,sizeof(marsch_path),"%s/%s",buch_path,marsch_entry->d_name);
                struct stat mst;
                if (stat(marsch_path,&mst)!=0||!S_ISDIR(mst.st_mode)) continue;

                DIR *file_dir=opendir(marsch_path);
                if (!file_dir) continue;
                struct dirent *file_entry;
                while ((file_entry=readdir(file_dir))!=NULL) {
                    if (file_entry->d_name[0]=='.') continue;
                    /* .hash und order.txt Dateien nie loeschen */
                    int flen=strlen(file_entry->d_name);
                    if (flen>5&&strcmp(file_entry->d_name+flen-5,".hash")==0) continue;
                    if (strcmp(file_entry->d_name,"order.txt")==0) continue;
                    /* Pruefen ob Datei auf Server-Liste ist */
                    int found=0;
                    int j;
                    for (j=0;j<list->count;j++) {
                        if (strcmp(list->files[j].buch,   buch_entry->d_name)==0 &&
                            strcmp(list->files[j].marsch, marsch_entry->d_name)==0 &&
                            strcmp(list->files[j].datei,  file_entry->d_name)==0) {
                            found=1; break;
                        }
                    }
                    if (!found) {
                        char del_path[SYNC_MAX_PATH];
                        snprintf(del_path,sizeof(del_path),"%s/%s",marsch_path,file_entry->d_name);
                        remove(del_path);
                        /* .hash Datei auch loeschen */
                        char hash_del[SYNC_MAX_PATH];
                        snprintf(hash_del,sizeof(hash_del),"%s.hash",del_path);
                        remove(hash_del);
                    }
                }
                closedir(file_dir);

                /* Leeren Marsch-Ordner loeschen */
                rmdir(marsch_path);
            }
            closedir(marsch_dir);

            /* Leeren Buch-Ordner loeschen */
            rmdir(buch_path);
        }
        closedir(buch_dir);
    }

    /* Sync-Log */
    char log_url[512];
    snprintf(log_url,sizeof(log_url),"http://%s:%d/api/sync_log",server_ip,port);
    char post_data[256];

    snprintf(post_data,sizeof(post_data),
             "{\"geraet\":\"%s\",\"instrument\":\"%s\"}",
             device_id,instrument);
    struct curl_slist *headers=NULL;
    headers=curl_slist_append(headers,"Content-Type: application/json");
    curl_easy_setopt(curl,CURLOPT_URL,log_url);
    curl_easy_setopt(curl,CURLOPT_POSTFIELDS,post_data);
    curl_easy_setopt(curl,CURLOPT_HTTPHEADER,headers);
    HttpBuffer log_buf={malloc(1),0};
    curl_easy_setopt(curl,CURLOPT_WRITEFUNCTION,write_buffer);
    curl_easy_setopt(curl,CURLOPT_WRITEDATA,&log_buf);
    curl_easy_perform(curl);
    free(log_buf.data);
    curl_slist_free_all(headers);

    free(list);
    if (enc_device) curl_free(enc_device);
    curl_easy_cleanup(curl);
    return SYNC_OK;
}

SyncResult register_device(const char *server_ip, int port) {
    CURL *curl = curl_easy_init();
    if (!curl) return SYNC_SERVER_ERROR;
    char device_id[64];
    build_device_id(device_id, sizeof(device_id));
    char url[512];
    snprintf(url, sizeof(url), "http://%s:%d/api/sync_log", server_ip, port);
    char post_data[256];
    snprintf(post_data, sizeof(post_data), "{\"geraet\":\"%s\",\"instrument\":\"\"}", device_id);
    struct curl_slist *headers = NULL;
    headers = curl_slist_append(headers, "Content-Type: application/json");
    curl_easy_setopt(curl, CURLOPT_URL, url);
    curl_easy_setopt(curl, CURLOPT_POSTFIELDS, post_data);
    curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers);
    curl_easy_setopt(curl, CURLOPT_TIMEOUT, 10L);
    HttpBuffer buf = {malloc(1), 0};
    curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, write_buffer);
    curl_easy_setopt(curl, CURLOPT_WRITEDATA, &buf);
    CURLcode res = curl_easy_perform(curl);
    free(buf.data);
    curl_slist_free_all(headers);
    curl_easy_cleanup(curl);
    return (res == CURLE_OK) ? SYNC_OK : SYNC_SERVER_ERROR;
}

int fetch_assigned_instruments(const char *server_ip, int port,
                               char assigned[][64], int max_count) {
    CURL *curl = curl_easy_init();
    if (!curl) return 0;
    char device_id[64];
    build_device_id(device_id, sizeof(device_id));
    char url[512];
    char *enc_id = curl_easy_escape(curl, device_id, 0);
    snprintf(url, sizeof(url), "http://%s:%d/api/geraete/%s/instrumente",
             server_ip, port, enc_id ? enc_id : device_id);
    if (enc_id) curl_free(enc_id);
    HttpBuffer buf = {malloc(1), 0};
    curl_easy_setopt(curl, CURLOPT_URL, url);
    curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, write_buffer);
    curl_easy_setopt(curl, CURLOPT_WRITEDATA, &buf);
    curl_easy_setopt(curl, CURLOPT_TIMEOUT, 10L);
    CURLcode res = curl_easy_perform(curl);
    curl_easy_cleanup(curl);
    if (res != CURLE_OK || !buf.data) { free(buf.data); return 0; }
    /* Parse JSON: {"instrumente": ["Horn_1", ...]} */
    int count = 0;
    const char *arr = strstr(buf.data, "[");
    if (arr) {
        arr++;
        while (*arr && *arr != ']' && count < max_count) {
            const char *q = strchr(arr, '"');
            if (!q) break;
            q++;
            const char *end = strchr(q, '"');
            if (!end) break;
            int len = (int)(end - q);
            if (len > 0 && len < 64) {
                strncpy(assigned[count], q, len);
                assigned[count][len] = '\0';
                count++;
            }
            arr = end + 1;
        }
    }
    free(buf.data);
    return count;
}
