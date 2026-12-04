2026-10-29 first probe exit 1: the initial replacement used BaseHandler, so the
stdlib default HTTPSHandler took precedence and attempted DNS lookup for the
reserved offline.invalid hostname. It failed with socket.gaierror [Errno 11001]
getaddrinfo failed, wrapped as urllib.error.URLError. No provider endpoint or
credential was configured and no HTTP response was obtained. This is a probe
setup failure, not product test evidence. Corrected probe subclasses HTTPSHandler
to replace the default and installs a deny-DNS guard before exercising redirects.
