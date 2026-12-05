import json
import re
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

# Global variables that simulate a database
notes_store = {}
next_note_id = 1

class RESTHandler(BaseHTTPRequestHandler):
    
    def send_json_response(self, status_code, payload=None):
        """Send an HTTP response with a JSON content type when a payload is provided."""
        # Centralize JSON serialization and response headers so routes can
        # supply just a status and payload.
        self.send_response(status_code)
        if payload is not None:
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(payload).encode('utf-8'))
        else:
            self.end_headers()

    def send_empty_response(self, status_code):
        """Send an HTTP response with an empty body (e.g., 204 or 404)."""
        # Finish a status-only response for routes that have no body,
        # including error responses.
        self.send_response(status_code)
        self.end_headers()

    def dispatch(self):
        """Route the request based on its URL path and HTTP method."""
        # Use one routing method for the supported HTTP verbs so path and
        # method checks share the same rules.
        parsed = urlparse(self.path)
        path = parsed.path
        method = self.command

        # 1. Root route
        if path == '/':
            if method == 'GET':
                return self.send_empty_response(200)
            return self.send_empty_response(405)

        # 2. JSON echo
        if path == '/echo':
            if method == 'GET':
                # Extract the decoded 'msg' parameter (e.g., %20 becomes a space)
                query = parse_qs(parsed.query)
                msg = query.get('msg', [''])[0]
                return self.send_json_response(200, {"msg": msg})
            return self.send_empty_response(405)

        # 3. POST /notes
        if path == '/notes':
            if method == 'POST':
                return self.handle_post_notes()
            return self.send_empty_response(405)

        # 4. GET or DELETE for /notes/<id>
        match = re.match(r'^/notes/([^/]+)$', path)
        if match:
            id_str = match.group(1)
            # Return 404 if the ID is not numeric
            if not id_str.isdigit():
                return self.send_empty_response(404)
            
            note_id = int(id_str)
            if method == 'GET':
                return self.handle_get_note(note_id)
            elif method == 'DELETE':
                return self.handle_delete_note(note_id)
            else:
                return self.send_empty_response(405) # E.g., PUT for /notes/1

        # 5. Any other path -> 404
        self.send_empty_response(404)

    # --- Resource handlers ---

    def handle_post_notes(self):
        # Validate the incoming note and assign it an ID so the client can
        # retrieve or delete it later.
        global next_note_id
        
        # Check the Content-Type header
        content_type = self.headers.get('Content-Type', '')
        # Split the header value to handle parameters such as in 'application/json; charset=utf-8'
        if content_type.split(';')[0].strip() != 'application/json':
            return self.send_empty_response(415)
        
        # Read the JSON request body
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length).decode('utf-8')
            data = json.loads(body)
        except (ValueError, json.JSONDecodeError):
            return self.send_empty_response(400) # Malformed JSON
            
        # Validate the text field
        if 'text' not in data or not isinstance(data['text'], str):
            return self.send_empty_response(400) # Missing or not a string
            
        # Store the note
        note_id = next_note_id
        notes_store[note_id] = data['text']
        next_note_id += 1
        
        self.send_json_response(201, {"id": note_id})

    def handle_get_note(self, note_id):
        # Look up a note by ID so the client receives its text or a 404 for an
        # unknown ID.
        if note_id in notes_store:
            self.send_json_response(200, {"id": note_id, "text": notes_store[note_id]})
        else:
            self.send_empty_response(404) # Missing note

    def handle_delete_note(self, note_id):
        # Remove a note by ID and report whether it existed using the response
        # status.
        if note_id in notes_store:
            del notes_store[note_id]
            self.send_empty_response(204)
        else:
            self.send_empty_response(404) # Missing note

    # Route these HTTP methods through dispatch
    do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = dispatch

def run(port=8080):
    # Bind the HTTP server to the requested port and close its listening
    # socket when serving stops.
    server_address = ('0.0.0.0', port)
    httpd = HTTPServer(server_address, RESTHandler)
    print(f"HTTP server started on port {port}...")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down the server...")
    finally:
        httpd.server_close()

if __name__ == '__main__':
    run()