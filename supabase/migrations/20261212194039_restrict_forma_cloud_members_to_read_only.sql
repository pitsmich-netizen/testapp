REVOKE ALL ON TABLE public.forma_cloud_members FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE public.forma_cloud_members TO authenticated;
