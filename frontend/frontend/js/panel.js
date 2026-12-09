// =====================================
// MIS PEDIDOS y PANEL DE ADMINISTRACIÓN
// =====================================

const ETIQUETA_ENTREGA = { retiro: "Retiro en local", despacho: "Despacho a domicilio" };

function escaparHtml(texto) {
    const div = document.createElement("div");
    div.textContent = texto === null || texto === undefined ? "" : String(texto);
    return div.innerHTML;
}

function etiquetaEstado(estado) {
    return `<span class="estado">${escaparHtml(String(estado).replace("_", " "))}</span>`;
}


// ------------------------------------------------- MIS PEDIDOS
const listaMisPedidos = document.querySelector("#listaMisPedidos");
const mensajeMisPedidos = document.querySelector("#mensajeMisPedidos");
const formConsultaPedido = document.querySelector("#formConsultaPedido");
const resultadoConsulta = document.querySelector("#resultadoConsulta");

function tarjetaPedido(pedido) {

    const items = (pedido.items || [])
        .map(i => `<li>${escaparHtml(i.ingredient_name)} × ${escaparHtml(i.quantity)}</li>`)
        .join("");

    return `
        <article class="tarjeta-pedido" data-pedido="${escaparHtml(pedido.id)}">
            <header>
                <span>Pedido #FB-${escaparHtml(pedido.id)}</span>
                ${etiquetaEstado(pedido.status)}
            </header>
            <ul>${items}</ul>
            <p>${escaparHtml(ETIQUETA_ENTREGA[pedido.delivery_method] || pedido.delivery_method)}
               · <strong>${formatearPrecio(pedido.total)}</strong></p>
            <p class="codigo">Código de seguimiento: ${escaparHtml(pedido.request_id || "—")}</p>
        </article>`;
}

async function cargarMisPedidos() {

    mostrarMensaje(mensajeMisPedidos, "");
    resultadoConsulta.hidden = true;

    if (!estadoSesion.usuario) {
        listaMisPedidos.innerHTML = "";
        mostrarMensaje(mensajeMisPedidos, "Inicia sesión para ver tus pedidos.");
        return;
    }

    listaMisPedidos.innerHTML = "<p>Cargando tus pedidos...</p>";

    try {
        const pedidos = await llamarApi("/orders/mine");

        listaMisPedidos.innerHTML = pedidos.length
            ? pedidos.map(tarjetaPedido).join("")
            : "<p>Aún no tienes pedidos. ¡Crea tu primera ensalada!</p>";

    } catch (error) {
        if (error.tipo === "sesion_expirada") return;   // ya se redirigió al login
        listaMisPedidos.innerHTML = "";
        mostrarMensaje(mensajeMisPedidos, textoDeError(error));
    }
}

formConsultaPedido.addEventListener("submit", async evento => {

    evento.preventDefault();

    if (!formConsultaPedido.reportValidity()) return;

    const numero = document.querySelector("#consultaNumero").value;

    resultadoConsulta.hidden = false;
    resultadoConsulta.classList.remove("mensaje-ok");
    resultadoConsulta.textContent = "Consultando...";

    try {
        const pedido = await llamarApi(`/orders/${encodeURIComponent(numero)}`);

        resultadoConsulta.classList.add("mensaje-ok");
        resultadoConsulta.textContent =
            `Pedido #FB-${pedido.id}: ${pedido.status}, total ${formatearPrecio(pedido.total)}.`;

    } catch (error) {
        if (error.tipo === "sesion_expirada") return;
        // 403 = el pedido existe pero es de otra persona; 404 = no existe
        resultadoConsulta.textContent = textoDeError(error);
    }
});


// ------------------------------------------------- PANEL (GraphQL)
const mensajePanel = document.querySelector("#mensajePanel");
const kpisPanel = document.querySelector("#kpisPanel");
const tablaPedidosPanel = document.querySelector("#tablaPedidosPanel");
const tablaIngredientesPanel = document.querySelector("#tablaIngredientesPanel");
const resultadoProfunda = document.querySelector("#resultadoProfunda");

// Una sola consulta que agrega Inventory (ingredients, availableIngredients)
// y Orders (totalOrders, totalSales, recentOrders). Profundidad: 3.
const CONSULTA_PANEL = `{
  dashboard {
    availableIngredients
    totalOrders
    totalSales
    recentOrders(limit: 8) {
      id customerName status total requestId
      items { ingredientName quantity }
    }
  }
  ingredients { id name category price stock }
}`;

// Supera la profundidad máxima (4 niveles > 3): el backend debe rechazarla
const CONSULTA_PROFUNDA = `{
  dashboard { recentOrders { items { ingredient { name } } } }
}`;

function pintarPanel(datos) {

    const d = datos.dashboard;

    kpisPanel.innerHTML = `
        <div class="kpi"><span>Ingredientes disponibles (Inventory)</span><strong>${escaparHtml(d.availableIngredients)}</strong></div>
        <div class="kpi"><span>Pedidos totales (Orders)</span><strong>${escaparHtml(d.totalOrders)}</strong></div>
        <div class="kpi"><span>Ventas acumuladas (Orders)</span><strong>${formatearPrecio(d.totalSales)}</strong></div>`;

    const filasPedidos = d.recentOrders.map(p => `
        <tr>
            <td>#FB-${escaparHtml(p.id)}</td>
            <td>${escaparHtml(p.customerName)}</td>
            <td>${etiquetaEstado(p.status)}</td>
            <td>${escaparHtml(p.items.map(i => `${i.ingredientName} ×${i.quantity}`).join(", "))}</td>
            <td>${formatearPrecio(p.total)}</td>
            <td class="codigo">${escaparHtml(p.requestId || "—")}</td>
        </tr>`).join("");

    tablaPedidosPanel.innerHTML = d.recentOrders.length
        ? `<table><thead><tr><th>Pedido</th><th>Cliente</th><th>Estado</th><th>Ingredientes</th><th>Total</th><th>Código</th></tr></thead><tbody>${filasPedidos}</tbody></table>`
        : "<p>No hay pedidos todavía.</p>";

    const filasIng = datos.ingredients.map(i => `
        <tr>
            <td>${escaparHtml(i.name)}</td>
            <td>${escaparHtml(i.category)}</td>
            <td>${formatearPrecio(i.price)}</td>
            <td class="${i.stock < 5 ? "stock-bajo" : ""}">${escaparHtml(i.stock)}</td>
        </tr>`).join("");

    tablaIngredientesPanel.innerHTML =
        `<table><thead><tr><th>Ingrediente</th><th>Categoría</th><th>Precio</th><th>Stock</th></tr></thead><tbody>${filasIng}</tbody></table>`;
}

async function cargarPanel() {

    mostrarMensaje(mensajePanel, "");
    resultadoProfunda.hidden = true;

    if (!esPersonal()) {
        kpisPanel.innerHTML = tablaPedidosPanel.innerHTML = tablaIngredientesPanel.innerHTML = "";
        mostrarMensaje(mensajePanel, "Esta pantalla es solo para personal autorizado.");
        return;
    }

    try {
        const respuesta = await consultarGraphQL(CONSULTA_PANEL);

        if (respuesta.errors && respuesta.errors.length) {
            throw new ErrorApi(
                "La consulta no pudo completarse: " + respuesta.errors[0].message,
                { tipo: "servicio", requestId: respuesta._requestId }
            );
        }

        pintarPanel(respuesta.data);

    } catch (error) {
        if (error.tipo === "sesion_expirada") return;
        mostrarMensaje(mensajePanel, textoDeError(error));
    }
}

document.querySelector("#btnActualizarPanel").addEventListener("click", cargarPanel);

document.querySelector("#btnConsultaProfunda").addEventListener("click", async () => {

    resultadoProfunda.hidden = false;
    resultadoProfunda.classList.remove("mensaje-ok");
    resultadoProfunda.textContent = "Enviando consulta de prueba...";

    try {
        const respuesta = await consultarGraphQL(CONSULTA_PROFUNDA);

        resultadoProfunda.textContent = respuesta.errors && respuesta.errors.length
            ? `Consulta rechazada por el servidor: ${respuesta.errors[0].message} ` +
              `(ID de correlación: ${respuesta._requestId})`
            : "El servidor ejecutó la consulta (no debería ocurrir).";

    } catch (error) {
        if (error.tipo === "sesion_expirada") return;
        resultadoProfunda.textContent = textoDeError(error);
    }
});


// ------------------------------------------------- carga por vista
document.addEventListener("fb:vista", evento => {
    if (evento.detail === "misPedidos") cargarMisPedidos();
    if (evento.detail === "panelAdmin") cargarPanel();
});
