from http.server import BaseHTTPRequestHandler, HTTPServer

# Global variable that shares the latest token between Tor and VPN requests
last_token = ""

class TorHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Serve the health check and let clients retrieve the latest token
        # submitted to /claim.
        global last_token
        
        # Rule 1: GET / -> 200
        if self.path == '/':
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Onion Service OK")
            
        # Rule 2b: GET /claim -> return the latest token
        elif self.path == '/claim':
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            self.wfile.write(last_token.encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        # Accept a token at /claim and store it so a later GET request can
        # retrieve it.
        global last_token
        
        # Rule 2a: POST /claim -> store the token from the request body
        if self.path == '/claim':
            content_length = int(self.headers.get('Content-Length', 0))
            # Read the request body and store it in the global variable
            last_token = self.rfile.read(content_length).decode('utf-8')
            
            self.send_response(200)
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

if __name__ == '__main__':
    # Listen on all interfaces on port 8090
    server_address = ('0.0.0.0', 8090)
    httpd = HTTPServer(server_address, TorHandler)
    print("Server listening on port 8090...")
    httpd.serve_forever()