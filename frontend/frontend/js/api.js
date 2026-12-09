// =====================================
// CLIENTE HTTP DEL GATEWAY (compartido por todas las pantallas)
// =====================================
// - Envía la cookie de sesión (credentials: "include").
// - Genera un X-Request-Id por llamada: es el código de correlación que
//   recorre Gateway -> servicios -> base de datos (Order.request_id).
// - Clasifica los errores para mostrar mensajes distintos al usuario.
// - Si el Gateway responde 401 con una sesión abierta, avisa a la capa de
//   sesión (window.FB_alExpirarSesion) para pedir un nuevo inicio de sesión.

const API_BASE = window.FRESHBOWL_API_BASE;

const estadoSesion = { usuario: null };
const trazaSolicitudes = [];   // últimas solicitudes (evidencia de correlación)

class ErrorApi extends Error {
    constructor(mensaje, { estado = 0, tipo = "otro", requestId = null } = {}) {
        super(mensaje);
        this.estado = estado;
        this.tipo = tipo;          // red | sesion | permiso | validacion | conflicto | no_encontrado | servicio | otro
        this.requestId = requestId;
    }
}

function nuevoRequestId() {
    const azar = (window.crypto && crypto.randomUUID)
        ? crypto.randomUUID().replace(/-/g, "")
        : Math.random().toString(16).slice(2) + Date.now().toString(16);
    return "ui-" + azar.slice(0, 24);
}

function nuevaClaveIdempotencia() {
    return "fb-" + nuevoRequestId().slice(3);
}

function tipoDeEstado(estado) {
    if (estado === 401) return "sesion";
    if (estado === 403) return "permiso";
    if (estado === 404) return "no_encontrado";
    if (estado === 409) return "conflicto";
    if (estado === 400 || estado === 422) return "validacion";
    if (estado >= 500) return "servicio";
    return "otro";
}

// Mensaje legible a partir de la respuesta de error del backend
function mensajeDeError(datos, estado) {

    const detalle = datos && datos.detail;

    if (typeof detalle === "string") {
        return detalle;
    }

    if (estado === 422 && Array.isArray(detalle) && detalle.length) {
        const campos = detalle
            .map(d => (d.loc || []).slice(1).join(".") || "datos")
            .filter((v, i, a) => a.indexOf(v) === i);
        return "Revisa los datos ingresados (" + campos.join(", ") + ").";
    }

    if (estado === 422) return "Revisa los datos ingresados.";
    if (estado === 401) return "Debes iniciar sesión.";
    if (estado === 403) return "No tienes permisos para esta operación.";
    if (estado >= 500) return "El servicio no está disponible. Intenta nuevamente en unos minutos.";

    return "No se pudo completar la operación. Intenta nuevamente.";
}

// Texto para mostrar al usuario: en fallos del servidor agrega el código
// de solicitud, que soporte puede buscar en los logs.
function textoDeError(error) {
    if (error instanceof ErrorApi && error.requestId &&
        (error.tipo === "servicio" || error.tipo === "otro")) {
        return `${error.message} (código de solicitud: ${error.requestId})`;
    }
    return error.message || "Ocurrió un error inesperado.";
}

function registrarTraza(entrada) {
    trazaSolicitudes.unshift(entrada);
    trazaSolicitudes.length = Math.min(trazaSolicitudes.length, 20);

    const pie = document.querySelector("#trazaSolicitud");
    if (pie) {
        pie.textContent =
            `Última solicitud: ${entrada.metodo} ${entrada.ruta} → ${entrada.estado || "sin respuesta"} · ` +
            `ID de correlación: ${entrada.requestId}`;
    }
}

async function llamarApi(ruta, opciones = {}) {

    const { idempotencyKey, sinManejoSesion, ...resto } = opciones;
    const requestId = nuevoRequestId();
    const metodo = (resto.method || "GET").toUpperCase();

    const cabeceras = {
        "Content-Type": "application/json",
        "X-Request-Id": requestId,
        ...(idempotencyKey ? { "Idempotency-Key": idempotencyKey } : {})
    };

    let respuesta;

    try {
        respuesta = await fetch(`${API_BASE}${ruta}`, {
            ...resto,
            headers: cabeceras,
            credentials: "include"
        });
    } catch (error) {
        registrarTraza({ requestId, metodo, ruta, estado: 0 });
        throw new ErrorApi(
            "No se pudo conectar con el servidor. Revisa tu conexión e intenta nuevamente.",
            { tipo: "red", requestId }
        );
    }

    // El Gateway devuelve el mismo id (o uno nuevo si el nuestro no era válido)
    const idRespuesta = respuesta.headers.get("X-Request-Id") || requestId;
    registrarTraza({ requestId: idRespuesta, metodo, ruta, estado: respuesta.status });

    let datos = null;

    try {
        datos = await respuesta.json();
    } catch (error) {
        datos = null;
    }

    if (!respuesta.ok) {
        const error = new ErrorApi(mensajeDeError(datos, respuesta.status), {
            estado: respuesta.status,
            tipo: tipoDeEstado(respuesta.status),
            requestId: idRespuesta
        });

        // 401 con sesión abierta = la sesión expiró (o fue invalidada)
        if (respuesta.status === 401 && estadoSesion.usuario && !sinManejoSesion) {
            error.tipo = "sesion_expirada";
            error.message = "Tu sesión expiró. Inicia sesión nuevamente para continuar.";
            if (typeof window.FB_alExpirarSesion === "function") {
                window.FB_alExpirarSesion();
            }
        }

        throw error;
    }

    datos = datos === null ? {} : datos;
    Object.defineProperty(datos, "_requestId", { value: idRespuesta, enumerable: false });
    Object.defineProperty(datos, "_estado", { value: respuesta.status, enumerable: false });

    return datos;
}

// Consulta GraphQL a través del Gateway
async function consultarGraphQL(consulta) {
    const resultado = await llamarApi("/graphql", {
        method: "POST",
        body: JSON.stringify({ query: consulta })
    });

    return resultado;
}
