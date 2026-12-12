-- Paired devices may read their own membership row, but all membership
-- creation and changes are performed by the trusted Edge Function only.
REVOKE ALL ON TABLE public.forma_cloud_members FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE public.forma_cloud_members TO authenticated;
