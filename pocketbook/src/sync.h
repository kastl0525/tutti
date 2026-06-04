#ifndef SYNC_H
#define SYNC_H

#define SYNC_MAX_FILES 1024
#define SYNC_MAX_PATH  512

typedef enum {
    SYNC_OK,
    SYNC_NO_NETWORK,
    SYNC_SERVER_ERROR,
    SYNC_DOWNLOAD_ERROR
} SyncResult;

typedef struct {
    char buch[256];
    char marsch[256];
    char datei[256];
    char hash[64];
    int  seite;
} SyncFile;

typedef struct {
    SyncFile files[SYNC_MAX_FILES];
    int      count;
} SyncFileList;

/* Callback für Fortschritt: current, total, filename */
typedef void (*SyncProgressCb)(int current, int total, const char *filename);

SyncResult sync_start(const char *server_ip, int port,
                      const char *instrument,
                      const char *local_base,
                      SyncProgressCb progress_cb,
                      int *downloaded, int *skipped);

/* Lauscht 3s auf UDP-Broadcast vom Server. Gibt 1 zurück + befüllt ip_out. */
int discover_server(char *ip_out, int ip_out_len);

/* Gerät ohne Instrument registrieren (POST /api/sync_log mit leerem Instrument) */
SyncResult register_device(const char *server_ip, int port);

/* Zugewiesene Instrumente vom Server laden. Gibt Anzahl zurück (0 = keine/Fehler).
   assigned[][64] wird mit Ordnernamen wie "Horn_1" befüllt. */
int fetch_assigned_instruments(const char *server_ip, int port,
                               char assigned[][64], int max_count);

#endif
