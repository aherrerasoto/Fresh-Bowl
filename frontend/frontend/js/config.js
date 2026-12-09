// Dirección del API Gateway de Fresh Bowl.
// Es el ÚNICO servicio del backend con el que habla el frontend.
// Con Docker Compose el gateway queda en el puerto 8000.
window.FRESHBOWL_API_BASE = "http://127.0.0.1:8000/api/v1";
