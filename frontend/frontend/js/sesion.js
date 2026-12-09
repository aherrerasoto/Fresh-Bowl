// =====================================
// SESIÓN: iniciar sesión, crear cuenta, cerrar sesión y expiración
// =====================================
// La sesión vive en una cookie HttpOnly que emite el servicio Auth a través
// del Gateway; el navegador nunca ve el token. Aquí solo guardamos los datos
// públicos del usuario para ajustar la interfaz.

const VISTAS = ["sesion", "misPedidos", "panelAdmin"];
const ROLES_PERSONAL = ["administrador", "tecnico"];

let vistaPendiente = null;   // a dónde volver tras iniciar sesión

const navMisPedidos = document.querySelector("#navMisPedidos");
const navPanel = document.querySelector("#navPanel");
const navSesion = document.querySelector("#navSesion");
const navUsuario = document.querySelector("#navUsuario");
const navSalir = document.querySelector("#navSalir");

const avisoSesion = document.querySelector("#avisoSesion");
const formLogin = document.querySelector("#formLogin");
const formRegistro = document.querySelector("#formRegistro");
const mensajeLogin = document.querySelector("#mensajeLogin");
const mensajeRegistro = document.querySelector("#mensajeRegistro");


function esPersonal() {
    return !!estadoSesion.usuario && ROLES_PERSONAL.includes(estadoSesion.usuario.role);
}

function ocultarPantallasDeCompra() {
    seccionInicio.style.display = "none";
    seccionCatalogo.classList.remove("visible");
    seccionPersonalizacion.classList.remove("visible");
    seccionCarrito.classList.remove("visible");
    seccionConfirmacion.classList.remove("visible");
}

function mostrarVista(id) {

    ocultarPantallasDeCompra();

    VISTAS.forEach(vista => {
        document.querySelector("#" + vista).classList.toggle("visible", vista === id);
    });

    window.scrollTo({ top: 0, behavior: "smooth" });

    // Cada vista carga sus datos al mostrarse
    document.dispatchEvent(new CustomEvent("fb:vista", { detail: id }));
}

function actualizarNavegacion() {

    const usuario = estadoSesion.usuario;

    navSesion.hidden = !!usuario;
    navSalir.hidden = !usuario;
    navMisPedidos.hidden = !usuario;
    navPanel.hidden = !esPersonal();
    navUsuario.hidden = !usuario;

    navUsuario.textContent = usuario
        ? `${usuario.full_name} (${usuario.role})`
        : "";
}

function mostrarAviso(texto) {
    avisoSesion.textContent = texto;
    avisoSesion.hidden = !texto;
}

function mostrarMensaje(elemento, texto) {
    elemento.textContent = texto;
    elemento.hidden = !texto;
}


// ---- Sesión expirada: el Gateway respondió 401 con una sesión abierta
window.FB_alExpirarSesion = () => {

    const vistaActual = VISTAS.find(
        v => document.querySelector("#" + v).classList.contains("visible")
    );

    vistaPendiente = vistaActual && vistaActual !== "sesion" ? vistaActual : null;
    estadoSesion.usuario = null;
    actualizarNavegacion();

    mostrarAviso("Tu sesión expiró. Inicia sesión nuevamente para continuar.");
    mostrarVista("sesion");
};


// ---- Navegación
[navMisPedidos, navPanel, navSesion].forEach(enlace => {
    enlace.addEventListener("click", evento => {
        evento.preventDefault();
        mostrarAviso("");
        mostrarVista(enlace.dataset.vista);
    });
});

navSalir.addEventListener("click", async evento => {

    evento.preventDefault();

    try {
        await llamarApi("/auth/logout", { method: "POST", sinManejoSesion: true });
    } catch (error) {
        console.error("Error al cerrar sesión:", error);
    }

    estadoSesion.usuario = null;
    vistaPendiente = null;
    actualizarNavegacion();

    // Volvemos al inicio limpio
    window.location.href = "index.html";
});


// ---- Iniciar sesión
function entrarTrasLogin() {

    const destino = vistaPendiente || (esPersonal() ? "panelAdmin" : "misPedidos");
    vistaPendiente = null;
    mostrarAviso("");
    mostrarVista(destino);
}

async function iniciarSesion(correo, clave, elementoMensaje) {

    const respuesta = await llamarApi("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email: correo, password: clave }),
        sinManejoSesion: true
    });

    estadoSesion.usuario = respuesta.user;
    actualizarNavegacion();
    prefillarDatosCliente();
    entrarTrasLogin();
}

formLogin.addEventListener("submit", async evento => {

    evento.preventDefault();
    mostrarMensaje(mensajeLogin, "");

    if (!formLogin.reportValidity()) return;

    const boton = document.querySelector("#btnLogin");
    boton.disabled = true;

    try {
        await iniciarSesion(
            document.querySelector("#loginCorreo").value,
            document.querySelector("#loginClave").value
        );
        formLogin.reset();
    } catch (error) {
        mostrarMensaje(mensajeLogin, textoDeError(error));
    } finally {
        boton.disabled = false;
    }
});


// ---- Crear cuenta (siempre rol cliente: lo decide el backend)
formRegistro.addEventListener("submit", async evento => {

    evento.preventDefault();
    mostrarMensaje(mensajeRegistro, "");

    if (!formRegistro.reportValidity()) return;

    const boton = document.querySelector("#btnRegistro");
    boton.disabled = true;

    const correo = document.querySelector("#registroCorreo").value;
    const clave = document.querySelector("#registroClave").value;

    try {
        await llamarApi("/auth/register", {
            method: "POST",
            body: JSON.stringify({
                full_name: document.querySelector("#registroNombre").value,
                email: correo,
                password: clave
            }),
            sinManejoSesion: true
        });

        await iniciarSesion(correo, clave);
        formRegistro.reset();
    } catch (error) {
        mostrarMensaje(mensajeRegistro, textoDeError(error));
    } finally {
        boton.disabled = false;
    }
});


// ---- Con sesión abierta, el formulario del pedido ya trae tus datos
function prefillarDatosCliente() {

    const usuario = estadoSesion.usuario;
    if (!usuario) return;

    const nombre = document.querySelector("#clienteNombre");
    const correo = document.querySelector("#clienteCorreo");

    if (!nombre.value) nombre.value = usuario.full_name;
    if (!correo.value) correo.value = usuario.email;
}


// ---- Al cargar: ¿ya hay una sesión válida?
async function restaurarSesion() {

    try {
        const usuario = await llamarApi("/auth/me", { sinManejoSesion: true });
        estadoSesion.usuario = usuario;
        prefillarDatosCliente();
    } catch (error) {
        estadoSesion.usuario = null;   // sin sesión: se navega como invitado
    }

    actualizarNavegacion();
}

restaurarSesion();
