
// =====================================
// 1. ELEMENTOS DEL HTML
// =====================================

const botonCrear = document.querySelector("#btnCrear");
const seccionInicio = document.querySelector("#inicio");
const seccionCatalogo = document.querySelector("#catalogo");

const listaIngredientes = document.querySelector("#listaIngredientes");
const cantidadIngredientes = document.querySelector("#cantidadIngredientes");

const buscador = document.querySelector("#buscador");
const botonesCategorias = document.querySelectorAll(".categoria");

const listaSeleccionados = document.querySelector("#listaSeleccionados");
const mensajeSeleccion = document.querySelector("#mensajeSeleccion");
const totalSeleccion = document.querySelector("#totalSeleccion");


// =====================================
// 2. VARIABLES
// =====================================

let ingredientes = [];
let categoriaActual = "Todos";

// Aquí guardaremos los ingredientes elegidos
let seleccionados = [];


// =====================================
// 3. FORMATEAR PRECIOS
// =====================================

function formatearPrecio(precio) {

    return "$" + precio.toLocaleString("es-CL");

}


// =====================================
// 4. CLIENTE HTTP DEL GATEWAY
// =====================================

// El cliente (llamarApi, errores, correlación) está en js/api.js


// =====================================
// 4.1 CONSULTAR INGREDIENTES (SERVICIO INVENTORY)
// =====================================

// El backend usa nombres en inglés; la interfaz usa los suyos.
function adaptarIngrediente(ingrediente) {

    return {
        id: ingrediente.id,
        nombre: ingrediente.name,
        categoria: ingrediente.category,
        descripcion: ingrediente.description || "",
        precio: ingrediente.price,
        imagen: ingrediente.image_url || "",
        disponible: ingrediente.available
    };
}

async function cargarIngredientes() {

    // Estado de carga
    cantidadIngredientes.textContent = "Cargando ingredientes...";

    listaIngredientes.innerHTML =
        "<p>Estamos buscando ingredientes disponibles.</p>";

    try {

        const datos = await llamarApi("/ingredients/?available=true");

        // Comprobamos que los datos sean una lista
        if (!Array.isArray(datos)) {
            throw new Error("El formato de los ingredientes no es válido.");
        }

        ingredientes = datos.map(adaptarIngrediente);

        // Mostramos los ingredientes
        mostrarIngredientes(ingredientes);

    } catch (error) {

        console.error("Error al cargar ingredientes:", error);

        cantidadIngredientes.textContent = "No se pudieron cargar los ingredientes.";

        // Mensaje de error
        listaIngredientes.innerHTML = "";

        const mensaje = document.createElement("p");
        mensaje.textContent =
            "Ocurrió un problema al consultar los ingredientes. " +
            textoDeError(error);

        // Botón para volver a intentar
        const botonReintentar = document.createElement("button");

        botonReintentar.textContent = "Reintentar";
        botonReintentar.className = "btn-principal";

        botonReintentar.addEventListener("click", cargarIngredientes);

        listaIngredientes.appendChild(mensaje);
        listaIngredientes.appendChild(botonReintentar);

    }

}



// =====================================
// 5. MOSTRAR TARJETAS
// =====================================

function mostrarIngredientes(datos) {

    listaIngredientes.innerHTML = "";

    cantidadIngredientes.textContent =
        `${datos.length} ingredientes · Hechos para combinar`;

    if (datos.length === 0) {

        listaIngredientes.innerHTML =
            "<p>No encontramos ingredientes disponibles.</p>";

        return;
    }

    datos.forEach(ingrediente => {

        const columna = document.createElement("div");

        columna.className = "col-6 col-lg-4";

        const tarjeta = document.createElement("article");

        tarjeta.className = "tarjeta-ingrediente";

        const precio = ingrediente.precio === 0
            ? "Incluido"
            : formatearPrecio(ingrediente.precio);

        const yaSeleccionado = seleccionados.some(
            item => item.id === ingrediente.id
        );

        tarjeta.innerHTML = `
            <img
                src="${ingrediente.imagen}"
                alt="${ingrediente.nombre}"
            >

            <div class="tarjeta-contenido">

                <small>${ingrediente.categoria}</small>

                <h3>${ingrediente.nombre}</h3>

                <p>${ingrediente.descripcion}</p>

                <div class="tarjeta-pie">

                    <span>${precio}</span>

                    <button
                        class="btn-agregar"
                        data-id="${ingrediente.id}"
                        aria-label="Agregar ${ingrediente.nombre}"
                        ${yaSeleccionado ? "disabled" : ""}
                    >
                        ${yaSeleccionado ? "✓" : "+"}
                    </button>

                </div>

            </div>
        `;

        columna.appendChild(tarjeta);

        listaIngredientes.appendChild(columna);

    });

}


// =====================================
// 6. FILTRAR POR CATEGORÍA
// =====================================

botonesCategorias.forEach(boton => {

    boton.addEventListener("click", () => {

        categoriaActual = boton.dataset.categoria;

        botonesCategorias.forEach(btn => {
            btn.classList.remove("activa");
        });

        boton.classList.add("activa");

        filtrarIngredientes();

    });

});


// =====================================
// 7. BUSCADOR
// =====================================

buscador.addEventListener("input", filtrarIngredientes);


function filtrarIngredientes() {

    const texto = buscador.value.toLowerCase();

    const resultados = ingredientes.filter(ingrediente => {

        const coincideCategoria =
            categoriaActual === "Todos" ||
            ingrediente.categoria === categoriaActual;

        const coincideBusqueda =
            ingrediente.nombre.toLowerCase().includes(texto);

        return coincideCategoria && coincideBusqueda;

    });

    mostrarIngredientes(resultados);

}


// =====================================
// 8. AGREGAR INGREDIENTES
// =====================================

listaIngredientes.addEventListener("click", function(evento) {

    const boton = evento.target.closest(".btn-agregar");

    if (!boton || boton.disabled) {
        return;
    }

    const id = Number(boton.dataset.id);

    const ingrediente = ingredientes.find(
        item => item.id === id
    );

    if (!ingrediente) {
        return;
    }

    seleccionados.push(ingrediente);

    mostrarIngredientes(
        ingredientes.filter(item =>
            categoriaActual === "Todos" ||
            item.categoria === categoriaActual
        ).filter(item =>
            item.nombre.toLowerCase().includes(
                buscador.value.toLowerCase()
            )
        )
    );

    actualizarSeleccion();

});


// =====================================
// 9. ACTUALIZAR RESUMEN
// =====================================

function actualizarSeleccion() {

    listaSeleccionados.innerHTML = "";

    if (seleccionados.length === 0) {

        mensajeSeleccion.textContent =
            "Todavía no has seleccionado ingredientes.";

    } else {

        mensajeSeleccion.textContent =
            `${seleccionados.length} ingredientes seleccionados.`;

    }

    let total = 0;

    seleccionados.forEach(ingrediente => {

        total += ingrediente.precio;

        const elemento = document.createElement("li");

        elemento.textContent =
            `${ingrediente.nombre} - ${
                ingrediente.precio === 0
                    ? "Incluido"
                    : formatearPrecio(ingrediente.precio)
            }`;

        listaSeleccionados.appendChild(elemento);

    });

    totalSeleccion.textContent = formatearPrecio(total);

}


// =====================================
// 10. MOSTRAR CATÁLOGO
// =====================================

botonCrear.addEventListener("click", () => {

    seccionInicio.style.display = "none";

    seccionCatalogo.classList.add("visible");

    seccionCatalogo.scrollIntoView({
        behavior: "smooth"
    });

});


// =====================================
// 11. INICIAR PROGRAMA
// =====================================

cargarIngredientes();

actualizarSeleccion();


// =====================================
// 12. PERSONALIZACIÓN DE LA ENSALADA
// =====================================

const botonContinuar = document.querySelector("#btnContinuar");

const seccionPersonalizacion =
    document.querySelector("#personalizacion");

const botonVolverCatalogo =
    document.querySelector("#btnVolverCatalogo");

const resumenPersonalizacion =
    document.querySelector("#resumenPersonalizacion");

const precioPersonalizacion =
    document.querySelector("#precioPersonalizacion");

const tamanoResumen =
    document.querySelector("#tamanoResumen");

const opcionesTamano =
    document.querySelectorAll('input[name="tamano"]');


// Precio inicial de la ensalada
let precioBase = 5500;


// Mostrar la pantalla de personalización
botonContinuar.addEventListener("click", () => {

    seccionCatalogo.classList.remove("visible");

    seccionPersonalizacion.classList.add("visible");

    actualizarPersonalizacion();

    seccionPersonalizacion.scrollIntoView({
        behavior: "smooth"
    });

});


// Volver al catálogo
botonVolverCatalogo.addEventListener("click", () => {

    seccionPersonalizacion.classList.remove("visible");

    seccionCatalogo.classList.add("visible");

    seccionCatalogo.scrollIntoView({
        behavior: "smooth"
    });

});


// Actualizar cuando se cambia el tamaño
opcionesTamano.forEach(opcion => {

    opcion.addEventListener("change", () => {

        if (opcion.checked) {

            precioBase = opcion.value === "grande"
                ? 7500
                : 5500;

            actualizarPersonalizacion();

        }

    });

});


// Actualizar el resumen y el precio
function actualizarPersonalizacion() {

    resumenPersonalizacion.innerHTML = "";

    seleccionados.forEach(ingrediente => {

        const elemento = document.createElement("li");

        elemento.textContent = ingrediente.nombre;

        resumenPersonalizacion.appendChild(elemento);

    });

    const totalAdicional = seleccionados.reduce(
        (suma, ingrediente) => suma + ingrediente.precio,
        0
    );

    const total = precioBase + totalAdicional;

    const opcionElegida = document.querySelector(
        'input[name="tamano"]:checked'
    );

    const nombreTamano = opcionElegida.value === "grande"
        ? "Grande"
        : "Normal";

    tamanoResumen.textContent =
        `Tamaño: ${nombreTamano}`;

    precioPersonalizacion.textContent =
        formatearPrecio(total);

}


// =====================================
// 13. CARRITO DE COMPRAS
// =====================================

const botonAgregarCarrito =
    document.querySelector("#btnAgregarCarrito");

const seccionCarrito =
    document.querySelector("#carrito");

const carritoTamano =
    document.querySelector("#carritoTamano");

const carritoIngredientes =
    document.querySelector("#carritoIngredientes");

const carritoPrecio =
    document.querySelector("#carritoPrecio");

const carritoSubtotal =
    document.querySelector("#carritoSubtotal");

const carritoTotal =
    document.querySelector("#carritoTotal");


// Agregar la ensalada al carrito
botonAgregarCarrito.addEventListener("click", () => {

    // Obtenemos el precio adicional de los ingredientes
    const totalAdicional = seleccionados.reduce(
        (suma, ingrediente) => suma + ingrediente.precio,
        0
    );

    // Calculamos el precio completo
    const precioFinal = precioBase + totalAdicional;

    // Obtenemos el tamaño seleccionado
    const opcionTamano = document.querySelector(
        'input[name="tamano"]:checked'
    );

    const nombreTamano = opcionTamano.value === "grande"
        ? "Grande"
        : "Normal";

    // Mostramos el tamaño
    carritoTamano.textContent =
        `Tamaño: ${nombreTamano}`;

    // Mostramos los ingredientes
    carritoIngredientes.innerHTML = "";

    seleccionados.forEach(ingrediente => {

        const elemento = document.createElement("li");

        elemento.textContent = ingrediente.nombre;

        carritoIngredientes.appendChild(elemento);

    });

    // Actualizamos los precios
    carritoPrecio.textContent = formatearPrecio(precioFinal);
    carritoSubtotal.textContent = formatearPrecio(precioFinal);
    carritoTotal.textContent = formatearPrecio(precioFinal);

    // Cambiamos de pantalla
    seccionPersonalizacion.classList.remove("visible");
    seccionCarrito.classList.add("visible");

    seccionCarrito.scrollIntoView({
        behavior: "smooth"
    });

});

// =====================================
// 14. CONFIRMACIÓN DEL PEDIDO (SERVICIOS ORDERS Y PAYMENTS)
// =====================================

const botonConfirmarPedido =
    document.querySelector("#btnConfirmarPedido");

const codigoSeguimiento = document.querySelector("#codigoSeguimiento");

const seccionConfirmacion =
    document.querySelector("#confirmacion");

const numeroPedido =
    document.querySelector("#numeroPedido");

const confirmacionTamano =
    document.querySelector("#confirmacionTamano");

const confirmacionIngredientes =
    document.querySelector("#confirmacionIngredientes");

const confirmacionTotal =
    document.querySelector("#confirmacionTotal");

const botonVolverInicio =
    document.querySelector("#btnVolverInicio");

const formCliente = document.querySelector("#formCliente");
const tipoEntrega = document.querySelector("#tipoEntrega");
const grupoDireccion = document.querySelector("#grupoDireccion");
const direccionEntrega = document.querySelector("#direccionEntrega");
const mensajePedido = document.querySelector("#mensajePedido");


// La dirección solo se pide para despacho
tipoEntrega.addEventListener("change", () => {

    const esDespacho = tipoEntrega.value === "despacho";

    grupoDireccion.hidden = !esDespacho;
    direccionEntrega.required = esDespacho;

});


function mostrarErrorPedido(texto) {

    mensajePedido.textContent = texto;
    mensajePedido.hidden = false;

}


// Crea el pedido en Orders y luego registra el pago en Payments.
// Los precios y el total los calcula el backend; el navegador solo envía
// ingredientes y cantidades.

// Clave de idempotencia del intento de compra en curso. Se mantiene mientras
// el contenido del pedido no cambie, de modo que un reintento (por ejemplo
// tras un corte de red) NO crea un segundo pedido. Se renueva al confirmar.
let intentoCompra = { clave: null, huella: null };

function claveParaPedido(cuerpo) {

    const huella = JSON.stringify(cuerpo);

    if (intentoCompra.huella !== huella) {
        intentoCompra = { clave: nuevaClaveIdempotencia(), huella };
    }

    return intentoCompra.clave;
}

async function enviarPedido() {

    const tamano = document.querySelector(
        'input[name="tamano"]:checked'
    ).value;

    const esDespacho = tipoEntrega.value === "despacho";

    const cuerpo = {
        customer_name: document.querySelector("#clienteNombre").value,
        customer_email: document.querySelector("#clienteCorreo").value,
        customer_phone: document.querySelector("#clienteTelefono").value,
        delivery_method: tipoEntrega.value,
        delivery_address: esDespacho ? direccionEntrega.value : null,
        size: tamano,
        items: seleccionados.map(ingrediente => ({
            ingredient_id: ingrediente.id,
            quantity: 1
        }))
    };

    const pedido = await llamarApi("/orders/", {
        method: "POST",
        body: JSON.stringify(cuerpo),
        idempotencyKey: claveParaPedido(cuerpo)
    });

    const pago = await llamarApi("/payments/", {
        method: "POST",
        body: JSON.stringify({
            order_id: pedido.id,
            payment_method: document.querySelector("#metodoPago").value
        })
    });

    return { pedido, pago };
}


botonConfirmarPedido.addEventListener("click", async () => {

    mensajePedido.hidden = true;

    if (seleccionados.length === 0) {
        mostrarErrorPedido("Selecciona al menos un ingrediente.");
        return;
    }

    if (!formCliente.reportValidity()) {
        return;
    }

    // Evitamos enviar el pedido más de una vez
    botonConfirmarPedido.disabled = true;

    botonConfirmarPedido.textContent = "Procesando pedido...";

    try {

        const { pedido, pago } = await enviarPedido();

        if (pago.status !== "aprobado") {
            throw new Error(
                "El pago fue rechazado. Puedes intentarlo nuevamente."
            );
        }

        numeroPedido.textContent = `PEDIDO #FB-${pedido.id}`;

        // Código que une esta pantalla con la solicitud y con el registro guardado
        codigoSeguimiento.textContent =
            `Código de seguimiento: ${pedido.request_id || pedido._requestId}`;

        // Compra terminada: el siguiente pedido usará una clave nueva
        intentoCompra = { clave: null, huella: null };

        confirmacionTamano.textContent = carritoTamano.textContent;

        // Total calculado y guardado por el backend
        confirmacionTotal.textContent = formatearPrecio(pedido.total);

        confirmacionIngredientes.innerHTML = "";

        pedido.items.forEach(item => {

            const elemento = document.createElement("li");

            elemento.textContent = item.ingredient_name;

            confirmacionIngredientes.appendChild(elemento);

        });

        seccionCarrito.classList.remove("visible");

        seccionConfirmacion.classList.add("visible");

        seccionConfirmacion.scrollIntoView({
            behavior: "smooth"
        });

    } catch (error) {

        console.error("Error al crear el pedido:", error);

        mostrarErrorPedido(textoDeError(error));

    } finally {

        // Restauramos el botón
        botonConfirmarPedido.disabled = false;

        botonConfirmarPedido.textContent = "Confirmar pedido →";

    }

});


// Volver al inicio
botonVolverInicio.addEventListener("click", () => {

    // Reiniciamos la selección
    seleccionados = [];
    precioBase = 5500;
    categoriaActual = "Todos";

    // Restauramos el tamaño normal
    document.querySelector(
        'input[name="tamano"][value="normal"]'
    ).checked = true;

    // Limpiamos la búsqueda y el formulario
    buscador.value = "";
    formCliente.reset();
    grupoDireccion.hidden = true;
    mensajePedido.hidden = true;

    // Restauramos la categoría activa
    botonesCategorias.forEach(boton => {
        boton.classList.toggle(
            "activa",
            boton.dataset.categoria === "Todos"
        );
    });

    actualizarSeleccion();
    mostrarIngredientes(ingredientes);

    // Ocultamos la confirmación
    seccionConfirmacion.classList.remove("visible");

    // Mostramos el inicio
    seccionInicio.style.display = "grid";

    window.scrollTo({
        top: 0,
        behavior: "smooth"
    });

});
