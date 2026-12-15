# Alcance integral y actualización de ALIANTA Financiera
Fecha: 2026-12-14
Rama de trabajo: work/backup-import-validation-2026-12-14

Este documento es la especificación funcional consolidada aprobada por Gerencia. Es alcance de implementación y pruebas; no declara como terminados módulos que todavía no estén programados.

## 1. Carteras y aislamiento
- Mantener dos carteras independientes: `socios_mas` (histórica) y `alianta_nueva` (operación nueva).
- Aislar clientes, expedientes, créditos, calendarios, pagos, renovaciones, gastos, caja, movimientos, saldos, reportes, permisos y respaldos.
- Cada operación debe pertenecer obligatoriamente a una cartera. No permitir cruces o traspasos implícitos.
- Incluir selector visible de cartera y mostrarla en encabezados, comprobantes y reportes.
- Gerencia puede consultar ambas y comparar indicadores, pero la comparación no fusiona datos.

## 2. Respaldo y restauración: solo JSON
- El único formato admitido para importar/exportar respaldos completos será JSON. No ofrecer importación de XLSX/CSV.
- Reconocer respaldos exportados por Socios Más, validar su estructura/versionado y asignarlos a la cartera histórica Socios Más.
- Reconocer respaldos nativos ALIANTA y asignarlos a ALIANTA Nueva.
- Si el JSON no se reconoce, detener la importación y explicar el motivo; no adivinar ni mezclar.
- Antes de restaurar, validar SHA-256, versión, fecha de exportación, IDs, relaciones, conteos y campos requeridos.
- Mostrar vista previa con altas, actualizaciones, registros ya existentes, conflictos, advertencias y errores.
- Exigir confirmación de Gerencia para restaurar; proceso transaccional e idempotente. Reimportar el mismo archivo no debe duplicar operaciones.
- Registrar lote, huella SHA-256, archivo/version, fecha de exportación, cartera destino, usuario que importa, fecha/hora real de importación y conteos.
- Preservar IDs, montos, fechas, estados y procedencia de origen. No corregir importes ni inconsistencias de forma automática.
- Mantener el respaldo histórico canónico `socios-mas-2026-12-14.json` como fuente de referencia hasta completar validación y autorización de carga.
- Nunca importar PIN o contraseñas antiguas como credenciales de acceso. Nunca guardar plantillas biométricas crudas dentro del JSON ni en tablas de aplicación.
- Los reportes pueden exportarse a PDF/Excel; esto no cambia la regla de que los respaldos restaurables son JSON.

## 3. Fechas retroactivas y trazabilidad
Permitir capturar desembolsos y demás operaciones que ya ocurrieron desde la semana anterior, usando su fecha efectiva real.
Cada movimiento debe guardar por separado:
- `operation_date`: fecha efectiva en que ocurrió.
- `created_at`: fecha/hora real de captura por el sistema.
- `created_by`: usuario autenticado que lo capturó.
- `updated_at` y `updated_by`: última modificación.
- `retroactive_reason`: motivo obligatorio cuando la fecha efectiva sea anterior a la captura.

Aplicar a alta/expediente de cliente, aprobación, desembolso, crédito, renovación, liquidación, calendario/cuotas, pago/cobranza, promesa de pago, gasto, nómina, entrada/salida de caja, entrega/recepción de capital, depósito, retiro, ajuste y conciliación.
- El calendario del crédito se calcula desde la fecha efectiva de desembolso y respeta días/modalidad de cobro configurados.
- Mostrar distintivo de captura retroactiva y conservar evidencia en auditoría.
- Los periodos cerrados no se reescriben silenciosamente: requieren autorización, motivo y asiento de ajuste trazable.
- No modificar pagos aplicados, cierres o saldos conciliados sin flujo de corrección autorizado.
- Reportes filtrables por fecha efectiva y por fecha/hora de captura.
- Restringir creación, aprobación y corrección por rol; Gerencia puede autorizar excepciones y Contraloría revisar.

## 4. Módulos operativos y financieros

### 4.1 Clientes y expediente inteligente
- Alta, edición, baja lógica, búsqueda, documentos, datos de contacto, referencias, domicilio y consentimiento.
- Historial íntegro por cliente, cartera y crédito; alertas de duplicados y documentos faltantes.
- Evaluación de capacidad de pago, comportamiento, riesgo, referencias y recomendaciones explicables.
- Estados del expediente: incompleto, enviado, en revisión, autorizado, rechazado y archivado.
- Autorización de expedientes conforme al flujo de Gerencia; bitácora de cada decisión.

### 4.2 Créditos, capital y renovaciones
- Solicitud, simulación, autorización, contrato/tabla, desembolso, seguimiento, liquidación y renovación.
- Parámetros configurables por producto: monto mínimo/máximo, tasa/cuota por cada mil, plazo, días de cobro, calendario, reglas de renovación y elegibilidad.
- Política inicial aprobada: montos de $5,000 a $10,000 MXN según solvencia, sujetos a autorización.
- Capturar capital solicitado, autorizado, entregado, saldo de capital, utilidad pactada, utilidad cobrada y saldo pendiente por separado.
- Renovación: cerrar el crédito anterior conforme a su liquidación; calcular saldo pendiente y efectivo neto entregado sin duplicar capital/utilidad ni pagos.
- Historial de reestructuras, convenios, quitas y ajustes con motivo y autorización.
- Simulador de crédito y escenarios de 30/60/90 días.

### 4.3 Cobranza y recibos
- Calendarios de cuotas, pagos parciales/totales, pagos anticipados, atrasos, promesas y seguimiento.
- Cuota exacta diaria cuando corresponda; calendario configurable por días hábiles y producto.
- Registrar fecha efectiva de pago y hora real de captura; prevenir folios/pagos duplicados.
- Recibo digital con folio único, QR verificable, cartera, cliente, crédito, importe y desglose aplicable.
- Geolocalización únicamente con consentimiento y durante la acción autorizada; no rastreo permanente.
- Alertas de pago no registrado, promesa vencida y diferencias de cobranza.

### 4.4 Caja, capital de asesores y tesorería
- Apertura/cierre diario por usuario, sucursal y cartera; saldo inicial, entradas, salidas, saldo esperado y contado.
- Entrega de capital a asesor, recepción de cobranza, depósitos, retiros, gastos, devoluciones y traspasos autorizados.
- Arqueos, comprobantes, diferencias, conciliaciones y autorización de ajustes.
- Caja individual por asesor y caja central; ningún movimiento sin cartera, usuario, fecha efectiva y evidencia/motivo según reglas.
- Alertas por diferencias, efectivo no entregado y movimientos inusuales.

### 4.5 Contabilidad, gastos y presupuesto
- Catálogo configurable de conceptos/cuentas, pólizas o asientos, ingresos, egresos y clasificación.
- Gastos con comprobante, responsable, sucursal, cartera, fecha efectiva y autorización.
- Presupuesto vs. real, cuentas por pagar/cobrar cuando aplique, tesorería y cierres mensuales.
- Separar capital recuperado, utilidad cobrada, utilidad proyectada, gastos y flujo de efectivo; no tratar sumas brutas como saldo de caja.

### 4.6 KPIs, tableros y dirección
- Cartera activa y vencida; capital colocado, recuperado, pendiente y disponible.
- Saldo de capital, utilidad pactada, utilidad cobrada/realizada y utilidad proyectada.
- Cobranza esperada vs. cobrada, porcentaje de cumplimiento, mora por monto y por clientes, recuperación y vencimientos.
- Clientes activos/nuevos, créditos vigentes/liquidados, renovaciones y retención.
- Desempeño por asesor, sucursal, zona, producto y cartera: colocación, recuperación, mora, productividad y rentabilidad.
- Tendencias semanales/mensuales, crecimiento, proyección 30/60/90 días y alertas configurables.
- Mostrar fórmula, periodo, fecha de corte y cartera de cada KPI; permitir navegar del indicador a los movimientos que lo componen.

### 4.7 Auditoría y control interno
- Bitácora append-only/inmutable a nivel de aplicación, con actor real, rol, cartera, acción, entidad/ID, valores antes/después, fecha de captura, fecha efectiva, dispositivo y motivo.
- Registro de inicio/cierre de sesión, autorizaciones, exportaciones/importaciones, restauraciones y cambios de permisos.
- Conciliaciones, revisiones, excepciones, reportes de diferencias y seguimiento de hallazgos.
- No permitir borrar físicamente movimientos financieros auditables; usar reversas/ajustes compensatorios.
- Contraloría puede revisar y observar; las correcciones se realizan mediante flujo autorizado, conservando original y trazabilidad.

### 4.8 Nómina y recursos humanos
- Empleados, puestos, sucursales, sueldos, comisiones, bonos, descuentos, anticipos y deducciones.
- Nómina semanal/quincenal, recibos, historial, incidencias, asistencia, permisos, vacaciones y expediente laboral.
- Aprobación y registro de pagos de nómina con su efecto en caja/contabilidad y auditoría.

### 4.9 Seguridad, prevención de fraude y biometría
- Roles y permisos aplicados en backend/RLS, no solo en la interfaz.
- Dispositivos autorizados, sesiones, cierre remoto, bloqueo por riesgo y recuperación segura.
- Doble autorización para operaciones de alto monto, límites y alertas configurables.
- Detectar pagos duplicados, alteraciones inusuales, diferencias y patrones de riesgo.
- Para nuevo crédito y renovación: verificación presencial del cliente en el dispositivo de la financiera mediante lector compatible; registrar referencia de verificación principal y respaldo, con consentimiento informado.
- No almacenar huellas ni plantillas biométricas crudas en Supabase ni en respaldos. Usar verificación segura del dispositivo/lector y guardar únicamente resultado, referencia técnica no reversible, consentimiento, fecha, dispositivo y operador; validar viabilidad legal/técnica antes de producción.

### 4.10 Comercial, sucursales y equipos
- Asesores, equipos, sucursales, oficinas, zonas, asignación de cartera y límites operativos.
- Ranking con métricas transparentes, referidos y seguimiento comercial.
- Permisos de asesor limitados a cartera/clientes asignados.

### 4.11 Portal, calendario, notificaciones y soporte
- Portal de cliente con estado de cuenta, pagos, comprobantes y avisos autorizados.
- Calendario financiero, vencimientos, tareas, promesas, alertas y notificaciones.
- Centro de ayuda, manuales, soporte y registro de incidencias.

### 4.12 Reportes
- PDF y Excel para reportes operativos, financieros, de cartera, cobranza, auditoría, caja, nómina y KPIs.
- Filtros por cartera, periodo efectivo, fecha de captura, asesor, sucursal y estado.
- Totales conciliables y detalle navegable. Los archivos de respaldo completos siguen siendo exclusivamente JSON.

## 5. Roles
- Gerencia: acceso total, administración, configuración, autorización, comparación de carteras y excepciones.
- Contraloría: revisión, auditoría, conciliación, reportes, observaciones y control; no debe poder borrar o alterar evidencia.
- Asesor: clientes, expedientes, créditos y cobranza asignados; caja y operaciones dentro de límites, sucursal y cartera autorizadas.
- La autorización de acciones debe validarse en servidor/RLS y registrar al usuario real, incluso cuando Gerencia ejecute una operación normalmente realizada por otro rol.

## 6. Criterios mínimos de aceptación
1. Socios Más y ALIANTA Nueva permanecen aisladas en consultas, escrituras, KPIs, reportes, caja y respaldos.
2. El JSON válido de Socios Más se reconoce, previsualiza y restaura solo a Socios Más; repetirlo no duplica datos.
3. Un JSON inválido o de origen desconocido se rechaza sin escrituras parciales.
4. Un desembolso retroactivo conserva fecha efectiva y timestamp real de captura; su calendario usa la fecha efectiva.
5. Correcciones a periodos cerrados generan autorización, motivo, reversa/ajuste y auditoría.
6. Los KPIs concilian con los registros fuente y muestran periodo, cartera y fórmula.
7. RLS/API impiden que un asesor lea o modifique datos fuera de su asignación.
8. Las operaciones financieras dejan evidencia no eliminable mediante la interfaz.
9. Se prueban Android, iPhone y web; un APK solo se publica después de compilar, instalar y probar acceso, sincronización, caja, crédito, cobranza, respaldos y auditoría.
10. La verificación biométrica no almacena plantillas crudas y no se habilita en producción hasta validar dispositivo, consentimiento y protección de datos.

## 7. Estado técnico conocido y límite de esta actualización
- La rama de trabajo contiene documentación funcional, no una implementación completa de estos módulos.
- La raíz del repositorio inspeccionada contiene README y un ZIP Android; no contiene el proyecto fuente React/TypeScript/Capacitor necesario para modificar pantallas, lógica, compilar y firmar un APK nuevo.
- Por ese motivo, no se puede afirmar que el APK haya sido actualizado ni generar honestamente un APK funcional a partir del material disponible.
- El APK de pruebas existente y la rama principal deben permanecer intactos. La implementación debe realizarse en esta rama cuando se incorpore el código fuente completo y sus instrucciones de compilación.
- No se ha importado el respaldo histórico ni se han alterado datos operativos de Supabase como parte de esta actualización.
