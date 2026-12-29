ALTER FUNCTION private.approve_alianta_loan(uuid) SET search_path TO '';
ALTER FUNCTION private.record_alianta_payment(uuid,numeric,uuid,text,text) SET search_path TO '';
ALTER FUNCTION public.withdraw_protection_balance(text,uuid,numeric,text) SET search_path TO '';
