ALTER TABLE public.forma_cloud_groups ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.forma_cloud_groups FROM PUBLIC, anon, authenticated;
