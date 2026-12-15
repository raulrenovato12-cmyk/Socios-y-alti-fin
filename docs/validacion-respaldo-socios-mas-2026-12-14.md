# Validación del respaldo histórico Socios Más — 2026-12-14

## Estado
- Fuente canónica: `socios-mas-2026-12-14.json`.
- `kind`: `socios-mas-backup`.
- `version` / `seedVersion`: `2026-09-08-cierre-al-corriente`.
- `exportedAt`: `2026-12-14T16:54:25.466Z`.
- Tamaño: 2,298,655 bytes.
- SHA-256: `991848a94a605a377970da1eb7c24f27504a44150c4e47fbfc3136839c759869`.
- Estado de importación: **NO IMPORTADO**. Esta validación no modificó datos operativos.

## Conteos del archivo
| Colección | Registros |
|---|---:|
| usuarios | 2 |
| clientes | 15 |
| creditos | 34 |
| cuotas | 1,052 |
| pagos | 625 |
| renovaciones | 14 |
| gastos | 53 |
| movimientos | 507 |
| configuracion | 22 |
| archivos | 8 |
| convenioEventos | 4 |

## Integridad comprobada
- No se encontraron IDs duplicados o nulos en las colecciones revisadas.
- No se encontraron referencias huérfanas en las relaciones creditos→clientes, cuotas→creditos, pagos→creditos/cuotas, renovaciones→créditos, gastos→usuarios, movimientos→usuarios, convenioEventos→clientes/créditos y archivos→clientes.

## Conciliación: diferencias que deben preservarse
| Concepto | Total MXN |
|---|---:|
| Créditos: monto | 545,390.00 |
| Créditos: total pactado | 836,967.26 |
| Créditos: utilidad pactada | 291,577.26 |
| Cuotas: importe programado | 836,967.50 |
| Cuotas: importe pagado | 478,333.29 |
| Pagos: monto | 478,333.29 |
| Pagos: capital | 395,137.79 |
| Pagos: utilidad | 83,195.50 |
| Gastos: importe | 165,346.00 |
| Movimientos: importe bruto | 723,349.29 |

**Diferencia detectada:** las cuotas programadas exceden el total pactado de créditos en $0.24 MXN. No redondear, redistribuir ni corregir automáticamente. La suma bruta de movimientos no debe tratarse como saldo de caja sin clasificar entradas y salidas.

## Estado de Supabase al validar
- Proyecto `ALIANTA-Financiera`: activo y saludable.
- Carteras: `socios_mas` (histórica) y `alianta_nueva` (nueva).
- Tablas operativas consultadas sin registros.
- `legacy_socios_mas.import_batches`: 1 lote previo.
- `legacy_socios_mas.records`: 0 registros.
- La clave primaria de `legacy_socios_mas.records` es `(entity_type, legacy_id)`, apta para carga idempotente por tipo e ID si se valida también la huella del respaldo.

## Mapeo propuesto de conservación
La primera carga debe conservar todas las colecciones como registros JSONB originales en el esquema privado `legacy_socios_mas`, sin traducir ni alterar valores. Usar `entity_type` igual al nombre exacto de la colección y `legacy_id` igual al `id` original como texto. El manifiesto debe guardar versión, fecha de exportación, SHA-256 y conteos.

La conversión posterior a tablas operativas (`clients`, `loans`, `installments`, `payments`, `renewals`, `expenses`, `cash_movements`) requiere mapeo explícito y pruebas de conciliación. `usuarios`, `configuracion`, `archivos` y `convenioEventos` también deben conservarse aunque no tengan equivalencia directa uno-a-uno.

## Protección de datos
- El respaldo contiene datos personales y campos de acceso de usuarios (incluidos PIN). No deben copiarse a tablas de autenticación, mostrarse en reportes ni exponerse a clientes.
- Mantener el esquema histórico sin exposición pública, con RLS y acceso restringido a tareas administrativas.
- No convertir PIN antiguos en contraseñas.
- Preservar metadatos y referencias de archivos; verificar binarios antes de migrar Storage.
- La futura autorización biométrica debe guardar consentimiento y eventos de verificación, nunca plantillas biométricas crudas.

## Próximos pasos seguros
1. Obtener el código fuente del ZIP en formato inspeccionable para verificar el importador actual.
2. Preparar importador por lotes, transaccional e idempotente, con validación de SHA-256 y conteos.
3. Ejecutar primero en entorno aislado o simulación sin escribir en tablas operativas.
4. Comparar conteos, relaciones y totales tras la carga histórica.
5. No mezclar `socios_mas` con `alianta_nueva`.
6. No modificar `main` ni el APK usado para pruebas hasta terminar la validación y autorizar publicación.

---
Documento de auditoría generado en la rama de trabajo. No contiene datos personales de clientes.
