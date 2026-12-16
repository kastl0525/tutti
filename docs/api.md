# Tutti API v2

Admin-Routen brauchen eine Web-Session, Geräte-Routen `Authorization: Bearer <token>`, öffentlich sind nur `/api/version`, `/api/catalog`, `/api/auth/login` und `/api/device/register`. Fehler immer als `{"error": {"code": str, "message": str}}` mit passendem HTTP-Status.

```
GET    /api/version                         → {version, api: 2}
GET    /api/catalog                         → {instruments: [...], groups: [...]}
POST   /api/auth/login {username,password}  → 204 | 401 | 429
POST   /api/auth/logout · GET /api/auth/me
GET    /api/books                           → [{id,name,march_count}]
POST   /api/books {name} · PATCH /api/books/{id} {name} · DELETE /api/books/{id}
GET    /api/books/{id}/marches              → [{id,name,label,position,part_count,page_count}]
POST   /api/books/{id}/marches {name}
PUT    /api/books/{id}/marches/order {march_ids}   # vollständige Liste, sonst 409
PATCH  /api/marches/{id} {name?,label?} · DELETE /api/marches/{id}
GET    /api/marches/{id}/parts              → [{instrument,page_count}]
GET    /api/marches/{id}/parts/{instrument} → [{id,number,hash,image_url}]
DELETE /api/marches/{id}/parts/{instrument}
GET    /api/pages/{id}/image · DELETE /api/pages/{id}
POST   /api/editor/sessions (multipart file)     → {session_id, pages:[{index}]}
POST   /api/editor/sessions/from-page/{page_id}   → {session_id, pages, source:{march_id,instrument,number}}
GET    /api/editor/sessions/{sid}/pages/{i}/{original|preview}
POST   /api/editor/sessions/{sid}/pages/{i}/preview {ops}
POST   /api/editor/sessions/{sid}/pages/{i}/save {ops, march_id, instrument, number?}  → {page_id}
DELETE /api/editor/sessions/{sid}
GET    /api/devices · PATCH /api/devices/{id} {name} · DELETE /api/devices/{id}
PUT    /api/devices/{id}/instruments {instruments}
POST   /api/device/register {serial, model}  → {device_id, token}
GET    /api/device/me                        → {name, instruments}
GET    /api/device/manifest/{instrument}     → {generated_at, books:[{id,name,marches:[{id,name,label,pages:[{id,hash}]}]}]} | 403
GET    /api/device/pages/{id}                → PNG | 403
```
