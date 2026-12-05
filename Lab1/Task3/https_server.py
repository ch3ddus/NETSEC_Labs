import json
import ssl
import threading
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from http import cookies

# In-memory dictionary for managing sessions (cookie_value -> username)
sessions = {}

class SecureHandler(BaseHTTPRequestHandler):
    
    def get_session_user(self):
        """Look up the session user using the session cookie."""
        # Resolve the cookie to a stored username so protected requests can
        # identify the logged-in user.
        if 'Cookie' in self.headers:
            c = cookies.SimpleCookie(self.headers['Cookie'])
            if 'session' in c:
                session_id = c['session'].value
                return sessions.get(session_id)
        return None

    def do_GET(self):
        # 1. Basic TLS endpoint
        # Serve the health check and expose the identity established by a
        # session cookie or a client certificate.
        if self.path == '/':
            self.send_response(200)
            self.end_headers()
            
        # 2. Verify the login session cookie
        elif self.path == '/me':
            user = self.get_session_user()
            if user:
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"user": user}).encode('utf-8'))
            else:
                self.send_response(401)
                self.end_headers()
                
        # 3. mTLS Client Authentication
        elif self.path == '/whoami':
            # Retrieve the client certificate, which is available only on port 8444
            cert = self.request.getpeercert()
            if not cert:
                self.send_response(401)
                self.end_headers()
                return
                
            # Find the Common Name (CN) in the certificate subject
            client_cn = None
            for sub in cert.get('subject', []):
                for key, value in sub:
                    if key == 'commonName':
                        client_cn = value
                        
            if client_cn:
                self.send_response(200)
                self.send_header('Content-Type', 'text/plain')
                self.end_headers()
                self.wfile.write(client_cn.encode('utf-8'))
            else:
                self.send_response(401)
                self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        # 2. Login
        # Handle login and issue a session cookie so subsequent requests can
        # identify the user.
        if self.path == '/login':
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length)
            try:
                data = json.loads(body)
                if data.get('password') == 'netsec':
                    user = data.get('user', 'unknown')
                    # Generate a random session ID and store it
                    session_id = str(uuid.uuid4())
                    sessions[session_id] = user
                    
                    # Set the required security attributes on the cookie
                    cookie_str = f"session={session_id}; Secure; HttpOnly"
                    
                    self.send_response(200)
                    self.send_header('Set-Cookie', cookie_str)
                    self.end_headers()
                else:
                    self.send_response(401) # Wrong password
                    self.end_headers()
            except (ValueError, json.JSONDecodeError):
                self.send_response(400)
                self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

def start_tls_server():
    """Start the TLS server on port 8443."""
    # Start the HTTPS listener for clients that authenticate the server
    # without presenting a certificate.
    httpd = HTTPServer(('0.0.0.0', 8443), SecureHandler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile="server.crt", keyfile="server.key")
    httpd.socket = context.wrap_socket(httpd.socket, server_side=True)
    print("TLS server listening on port 8443...")
    httpd.serve_forever()

def start_mtls_server():
    """Start the mTLS server on port 8444 and require a client certificate."""
    # Start a separate HTTPS listener that verifies client certificates so
    # /whoami can use the peer identity.
    httpd = HTTPServer(('0.0.0.0', 8444), SecureHandler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile="server.crt", keyfile="server.key")
    
    # Require a client certificate and verify it against the course CA
    context.verify_mode = ssl.CERT_REQUIRED
    context.load_verify_locations(cafile="ca.crt")
    
    httpd.socket = context.wrap_socket(httpd.socket, server_side=True)
    print("mTLS server listening on port 8444...")
    httpd.serve_forever()

if __name__ == '__main__':
    # Run both servers concurrently in separate threads
    t1 = threading.Thread(target=start_tls_server, daemon=True)
    t2 = threading.Thread(target=start_mtls_server, daemon=True)
    t1.start()
    t2.start()
    
    try:
        # Keep the main thread alive
        t1.join()
        t2.join()
    except KeyboardInterrupt:
        print("\nShutting down the servers...")