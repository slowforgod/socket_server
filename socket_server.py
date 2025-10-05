import os
import datetime
import socket
import re 

class SocketServer:
    def __init__(self):
        self.bufsize = 1024 
        try:
            with open('./response.bin', 'rb') as file:
                self.RESPONSE = file.read() 
        except FileNotFoundError:
            self.RESPONSE = (
                b"HTTP/1.1 200 OK\r\nServer: socket server v0.1\r\nContent-Type: text/plain\r\n\r\n"
                b"<html><head><title>socket server</title></head><body>I've got your message</body></html>"
            )
            
        self.DIR_PATH = './request'
        self.createDir(self.DIR_PATH)

    def createDir(self, path):
        try:
            if not os.path.exists(path):
                os.makedirs(path)
        except OSError:
            print("Error: Failed to create the directory.")

    def save_request_raw(self, request_data):
        now = datetime.datetime.now()
        file_name = now.strftime("%Y-%m-%d-%H-%M-%S.bin")
        file_path = os.path.join(self.DIR_PATH, file_name)
        
        if request_data:
            with open(file_path, "wb") as f:
                f.write(request_data)
            print(f"📦 [실습 1 처리] Raw request saved to: {file_path}")

    def parse_and_save_multipart(self, request_data):
        if not request_data:
            return
            
        try:
            header_end = request_data.find(b'\r\n\r\n')
            if header_end == -1:
                self.save_request_raw(request_data)
                return

            header_bytes = request_data[:header_end].decode('utf-8', errors='ignore')
            body_bytes = request_data[header_end + 4:]

            boundary = None
            for line in header_bytes.split('\r\n'):
                if line.startswith('Content-Type:') and 'multipart/form-data' in line:
                    match = re.search(r'boundary=([^\s;]+)', line)
                    if match:
                        boundary = (b'--' + match.group(1).encode('utf-8')).strip()
                        break

            if not boundary:
                self.save_request_raw(request_data)
                return

            parts = body_bytes.split(boundary) 
            
            image_saved = False
            
            for part in parts[1:-1]:
                part = part.strip()
                if not part: continue

                part_header_end = part.find(b'\r\n\r\n')
                if part_header_end == -1: continue
                
                part_header = part[:part_header_end].decode('utf-8', errors='ignore')
                part_body = part[part_header_end + 4:]

                is_image = False
                filename = None
                
                for line in part_header.split('\r\n'):
                    line = line.strip()
                    
                    if line.lower().startswith('content-disposition:') and 'filename=' in line:
                        match = re.search(r'filename="([^"]+)"', line)
                        if match:
                            filename = match.group(1)
                    
                    if line.lower().startswith('content-type:') and line.lower().find('image/') != -1:
                        is_image = True
                
                if is_image and filename:
                    safe_filename = os.path.basename(filename) 
                    file_path = os.path.join(self.DIR_PATH, safe_filename)
                    
                    with open(file_path, "wb") as f:
                        f.write(part_body)
                    print(f"✅ [실습 2 완료] Image file saved: {file_path}")
                    image_saved = True
                    break

            if not image_saved:
                 self.save_request_raw(request_data)
            
        except Exception as e:
            print(f"Error during multipart parsing/saving: {e}")
            self.save_request_raw(request_data)


    def run(self, ip, port):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((ip, port))
        self.sock.listen(10)
        
        try:
            while True:
                clnt_sock, req_addr = self.sock.accept()
                clnt_sock.settimeout(5.0) 
                
                request_data = b""
                
                while True:
                    try:
                        chunk = clnt_sock.recv(self.bufsize) 
                        if not chunk:
                            break
                        request_data += chunk
                        if len(chunk) < self.bufsize:
                            break
                    except socket.timeout:
                        break
                    except Exception as e:
                        print(f"Error during data reception: {e}")
                        break

                self.parse_and_save_multipart(request_data)
                
                clnt_sock.sendall(self.RESPONSE)
                clnt_sock.close()
                
        except KeyboardInterrupt:
            print("\r\nStop the server...")
            self.sock.close()

if __name__ == "__main__":
    server = SocketServer()
    server.run("127.0.0.1", 8000)