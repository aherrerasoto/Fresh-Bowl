# 4. Paquete de evidencias (E)

Las capturas de las pruebas automáticas se generan en `e2e/evidencias/` (`<prueba>_escritorio.png` y `<prueba>_movil.png`). Registre aquí cada archivo que adjunte al informe, con el RUN que lo produjo.

| ID | Archivo | Prueba | RUN | Qué demuestra |
|---|---|---|---|---|
| E-01 | e2e/evidencias/p01_catalogo_*.png | P-01 |  | Catálogo servido por Inventory |
| E-02 | e2e/evidencias/p02_login_fallido_*.png | P-02 |  | Mensaje de credenciales incorrectas |
| E-03 | e2e/evidencias/p03_mis_pedidos_*.png | P-03 |  | Pedidos propios con código |
| E-04 | e2e/evidencias/p04_pedido_ajeno_denegado_*.png | P-04 |  | Denegación de pedido ajeno |
| E-05 | e2e/evidencias/p05_confirmacion_*.png + p05_mis_pedidos_con_codigo_*.png | P-05 |  | Código de correlación UI = dato guardado |
| E-06 | e2e/evidencias/p06_panel_admin_*.png | P-06 |  | Panel GraphQL con Inventory + Orders |
| E-07 | e2e/evidencias/p07_graphql_profundidad_*.png | P-07 |  | Rechazo por profundidad |
| E-08 | e2e/evidencias/p08_cliente_sin_panel_*.png | P-08 |  | Cliente sin panel |
| E-09 | e2e/evidencias/p09_sesion_expirada_*.png | P-09 |  | Aviso de sesión expirada |
| E-10 | e2e/evidencias/p10_error_de_red_*.png | P-10 |  | Error de red diferenciado |
| E-11 | e2e/evidencias/p14_responsive_login_*.png | P-14 |  | Diseño móvil |
| E-12 | e2e/backend.log (líneas con el request_id de E-05) | P-05 |  | Traza del mismo ID en gateway, orders e inventory |
| E-13 | Salida de `python scripts/run_tests.py` | P-15 |  | Suites backend |
| E-14 | Salida de `docker compose ps` y `smoke_test.py` | P-16 |  | Despliegue y aislamiento |
