-- Deletes every session whose expiry time has passed.
CREATE OR REPLACE PROCEDURE nav_delete_expired_sessions()
LANGUAGE sql
AS $$
  DELETE FROM nav_sessions WHERE expires_at < now();
$$;
