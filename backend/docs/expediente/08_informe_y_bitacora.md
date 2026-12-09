# 8. Informe final y bitácora

## 8.1 Estructura del informe

1. Alcance y arquitectura (`docs/SISTEMAS_COMPONENTES.md`, `docs/UML.md`).
2. Inventario de flujos, requisitos y CA (`01_inventario_flujos.md`).
3. Método: pruebas automáticas (pytest, Playwright) y manuales; entornos.
4. Resultados por RUN (`03_registro_ejecucion.md`) y evidencias (`04_paquete_evidencias.md`).
5. Incidentes y correcciones (`05_bitacora_incidentes.md`).
6. Indicadores (`06_indicadores.md`).
7. Conclusiones por requisito (`07_matriz_conclusiones.md`).
8. Limitaciones conocidas (abajo) y trabajo futuro.

## 8.2 Limitaciones conocidas (declararlas, no ocultarlas)

- El pago es simulado (no hay proveedor real).
- El JWT usa HS256 con clave compartida entre Auth y Gateway; mejora: clave asimétrica.
- Un pedido de invitado con la cookie ya vencida se crea como pedido de invitado (la ruta de compra es pública).
- Docker (`vault-init`, Dockerfiles) debe verificarse en el equipo del evaluado antes de citarlo como evidencia (P-16).
- SQLite por servicio: apto para la demostración, no para producción.

## 8.3 Bitácora

| Fecha | Responsable | Actividad | Resultado / enlace (commit, RUN, evidencia) |
|---|---|---|---|
|  |  |  |  |
