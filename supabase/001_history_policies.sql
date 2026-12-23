-- Existing analyses table: add ownership policies only; keep RLS enabled.
-- No records are modified or deleted. No UPDATE policy is granted.
begin;
create policy "ATS users read own analyses"
on public.analyses for select to authenticated
using ((select auth.uid()) = user_id);
create policy "ATS users insert own analyses"
on public.analyses for insert to authenticated
with check ((select auth.uid()) = user_id);
create policy "ATS users delete own analyses"
on public.analyses for delete to authenticated
using ((select auth.uid()) = user_id);
commit;
