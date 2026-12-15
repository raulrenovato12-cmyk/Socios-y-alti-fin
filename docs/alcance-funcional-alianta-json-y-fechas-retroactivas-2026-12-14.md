# Actualización de alcance funcional — ALIANTA Financiera
Fecha: 2026-12-14
Rama: work/backup-import-validation-2026-12-14

## 1. Formato de respaldos
- El formato admitido para importar y exportar respaldos será JSON.
- No ofrecer importación de respaldos XLSX, CSV u otros formatos.
- Validar estructura, versión, fecha de exportación, integridad, identificadores y relaciones antes de restaurar.
- Mostrar vista previa e informe de errores/advertencias antes de confirmar.
- Restauración transaccional e idempotente: reimportar el mismo respaldo no duplica registros.
- Conservar registros originales y procedencia.
- Permitir respaldar/restaurar Socios Más y ALIANTA Nueva por separado; nunca combinar carteras automáticamente.
- Registrar lote, SHA-256, versión, fecha de exportación, usuario, fecha de captura y conteos.
- No convertir PIN, credenciales ni datos biométricos en credenciales de autenticación.
- El respaldo canónico histórico es socios-mas-2026-12-14.json, exportado el 14-12-2026.

Pendiente: confirmar qué significa exactamente “cuentas C O N” y cuál es el sistema/origen de esos JSON. No asumir nombre, estructura ni compatibilidad sin un ejemplo o nombre exacto.

## 2. Captura con fechas anteriores
Permitir registrar operaciones cuya fecha efectiva sea anterior a hoy, incluidos los desembolsos realizados desde la semana anterior.
Cada registro debe conservar por separado:
- operation_date: fecha efectiva en que ocurrió.
- created_at: fecha/hora real de captura en ALIANTA.
- created_by: usuario autenticado que capturó.
- updated_at y updated_by: datos de modificación.
- Motivo de captura retroactiva cuando corresponda.

Aplicar a altas de clientes/expedientes, desembolsos, créditos, renovaciones, cuotas/calendarios, pagos/cobranza, gastos, entradas/salidas/depósitos/retiros y movimientos de caja. Para periodos cerrados, aperturas/cierres y conciliaciones, permitir ajustes explícitos y auditados.

Reglas: calcular calendario desde la fecha efectiva de desembolso y respetar modalidad/días de cobro; nunca sustituir fecha efectiva por fecha de captura; marcar operaciones retroactivas en auditoría; no alterar silenciosamente cierres, saldos conciliados o pagos registrados; exigir autorización, motivo y asiento de ajuste trazable cuando el periodo esté cerrado; evitar duplicados; restringir según rol. Reportes consultables por fecha efectiva y fecha de captura.

## 3. Módulos aprobados
### Operación crediticia
Clientes y expedientes; créditos, desembolsos, renovaciones y liquidaciones; calendarios y cobranza; promesas de pago; geolocalización consentida; recibos digitales con folio/QR; caja de asesor; simulador, análisis de riesgo, proyecciones 30/60/90 días y expediente inteligente.

### Personal y nómina
Empleados, sueldos, comisiones, bonos, descuentos, anticipos, nómina semanal/quincenal, recibos, historial laboral, expedientes, permisos, asistencia e incidencias.

### Caja, tesorería y finanzas
Apertura/cierre diario, saldos, entradas/salidas, arqueos, entrega de capital a asesores, recepción de cobranza, depósitos, retiros, conciliaciones, gastos, presupuestos, tesorería y cierre mensual.

### Inteligencia y dirección
Cartera activa, capital colocado/recuperado/disponible, utilidad realizada/proyectada, cobranza, morosidad, clientes, renovaciones, productividad/rentabilidad por asesor/sucursal/zona, crecimiento semanal/mensual, alertas e indicadores.

### Auditoría, seguridad y control
Bitácora inmutable con actor, fecha/hora de captura y fecha efectiva; revisiones, conciliaciones y autorizaciones; dispositivos autorizados, bloqueo y cierre remoto; doble autorización de montos altos; alertas de pagos duplicados/movimientos inusuales; respaldos JSON; biometría con consentimiento y dos verificaciones de huella (principal y respaldo) para liberar nuevo crédito/renovación, sin guardar plantillas biométricas crudas en la base de datos.

### Comercial y estructura
Asesores, rankings, referidos, sucursales, oficinas, zonas, equipos, calendario financiero, notificaciones y alertas.

### Servicios y soporte
Portal del cliente, estados de cuenta, ayuda, manuales, soporte y reportes PDF/Excel de consulta/salida. Los respaldos importables/exportables siguen siendo exclusivamente JSON.

## 4. Roles y separación de carteras
- Gerencia: acceso total.
- Contraloría: control, auditoría, revisión y conciliación.
- Asesor: operación diaria dentro de cartera/sucursal/permisos asignados.
- Permisos también en backend/RLS, no solo interfaz.
- Bitácora identifica al usuario real que ejecuta cada acción.
- Carteras independientes: socios_mas (histórica) y alianta_nueva (nueva).
- Aislar clientes, créditos, pagos, movimientos, saldos, reportes y permisos. No mezclar ni migrar entre carteras implícitamente.

## 5. Estado
Este documento actualiza el alcance funcional y criterios de aceptación; no afirma que los módulos estén implementados ni que el respaldo ya haya sido importado. Desarrollar y probar en rama/entorno separado. No modificar main ni el APK de pruebas hasta validar y autorizar publicación.
