-- Cobranza may read configured outbound WhatsApp lines, but only Gerencia may manage them.
drop policy if exists collection_lines_read_authorized on public.collection_whatsapp_lines;
create policy collection_lines_read_authorized
on public.collection_whatsapp_lines
for select
to authenticated
using (public.current_app_role() in ('gerencia', 'contraloria', 'asesor', 'cobranza'));
