import hashlib
from quart import Quart, request, Response

app = Quart(__name__)

@app.route('/', methods=['GET'])
async def index():
    # Provide a basic response and advertise the HTTP/3 port to clients using
    # an earlier HTTP version.
    http_version = request.scope.get('http_version', '1.1')
    headers = {}
    
    if http_version != '3':
        headers['Alt-Svc'] = 'h3=":4433"'
        
    return Response("OK\n", status=200, headers=headers)

@app.route('/proto', methods=['GET'])
async def proto():
    # Report the negotiated HTTP version so clients can verify which protocol
    # handled the request.
    http_version = request.scope.get('http_version', '1.1')
    if http_version == '3':
        return "HTTP/3\n"
    elif http_version == '2':
        return "HTTP/2\n"
    else:
        return "HTTP/1.1\n"

@app.route('/hash', methods=['POST'])
async def hash_body():
    # Hash the raw request bytes so clients can compare the returned SHA-256
    # digest with a local calculation.
    body = await request.get_data()
    hash_hex = hashlib.sha256(body).hexdigest()
    return f"{hash_hex}\n"