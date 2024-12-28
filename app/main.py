from collections import OrderedDict
import json
import sys

import bencodepy as bencode
import requests
import hashlib
import socket
from dataclasses import dataclass

@dataclass
class Peer:
    ip: str
    port: int
    connection: socket.socket = None
    peer_id: str = None
    
    def connect(self):
        self.connection = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.connection.connect((self.ip, int(self.port)))
        return self.connection
    
    def close(self):
        self.connection.close()
        self.connection = None

    @classmethod
    def from_bytes(cls, data: bytes):
        ip = ".".join(str(part) for part in data[:-2])
        port = int.from_bytes(data[-2:], byteorder='big', signed=False)
        return cls(ip, port)

@dataclass
class TorrentInfo:
    info_hash: bytes
    piece_length: int
    pieces: list[bytes]
    length: int
    name: str
    announce: str

@dataclass
class Torrent:
    peers: list[Peer]
    info: TorrentInfo

    def __init__(self, torrent_file: str):
        with open(torrent_file, "rb") as file:
            decoded = bencode.decode(file.read())
            self.info = TorrentInfo(
                info_hash=hashlib.sha1(bencode.bencode(decoded[b'info'])).digest(),
                piece_length=decoded[b'info'][b'piece length'],
                pieces=[decoded[b'info'][b'pieces'][i:i+20] for i in range(0, len(decoded[b'info'][b'pieces']), 20)],
                length=decoded[b'info'][b'length'],
                name=decoded[b'info'][b'name'].decode(),
                announce=decoded[b'announce'].decode()
            )
            self.peers = self.get_peers(decoded[b'announce'].decode())
    
    def get_peers(self, url: str):
        info_hash = self.info.info_hash
        params = {
            'info_hash': info_hash,
            'port': 6881,
            'uploaded': 0,
            'downloaded': 0,
            'left': self.info.length,
            'compact': 1,
            'peer_id': ''.join(["x" for _ in range(20)])
        }
        r = requests.get(url, params=params)
        response = bencode.decode(r.content)
        peers = []
        if b'peers' in response:
            peers = chunks(response[b'peers'], 6)
        return [Peer.from_bytes(p) for p in peers]
    
    def handshake(self, ip: str, port: int):
        peer = None
        for p in self.peers:
            if p.ip == ip and p.port == port:
                peer = p
                break

        if not peer:
            raise ValueError("Peer not found")
        msg = b"\x13BitTorrent protocol\x00\x00\x00\x00\x00\x00\x00\x00" + self.info.info_hash + ''.join(["x" for _ in range(20)]).encode()
        connection = peer.connect()
        connection.settimeout(10)
        connection.send(msg)
        try:
            response = connection.recv(68)
            peer_id = response[48:]
            peer.peer_id = peer_id.hex()
            return connection, peer
        except socket.timeout:
            print("Handshake timed out")
            connection.close()
            return None

# json.dumps() can't handle bytes, but bencoded "strings" need to be
# bytestrings since they might contain non utf-8 characters.
#
# Let's convert them to strings for printing to the console.
def convert_bytes_recursive(obj):
    """Recursively convert any byte strings to regular strings in the data structure."""
    if isinstance(obj, bytes):
        try:
            return obj.decode()
        except:
            return "unknown"
    
    if isinstance(obj, dict):
        return {
            (key.decode() if isinstance(key, bytes) else key): convert_bytes_recursive(value)
            for key, value in obj.items()
        }
    elif isinstance(obj, list):
        return [convert_bytes_recursive(item) for item in obj]
    elif isinstance(obj, tuple):
        return tuple(convert_bytes_recursive(item) for item in obj)
    elif isinstance(obj, set):
        return {convert_bytes_recursive(item) for item in obj}
    
    return obj

def chunks(lst, n):
    """Yield successive n-sized chunks from lst."""
    for i in range(0, len(lst), n):
        yield lst[i:i + n]

def main():
    command = sys.argv[1]

    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!", file=sys.stderr)

    if command == "decode":
        bencoded_value = sys.argv[2].encode()
        decoded = convert_bytes_recursive(bencode.decode(bencoded_value))
        print(json.dumps(decoded))
    elif command == "info":
        file_path = sys.argv[2]
        torrent = Torrent(file_path)
        print("Tracker URL:", torrent.info.announce)
        print("Length:", torrent.info.length)
        print("Info Hash:", torrent.info.info_hash.hex())
        print("Piece Length:", torrent.info.piece_length)
        print("Piece Hashes:")
        for piece in torrent.info.pieces:
            print(piece.hex())
    elif command == "peers":
        file_path = sys.argv[2]
        with open(file_path, "rb") as torrent_file:
            decoded = bencode.decode(torrent_file.read())
            url = decoded[b'announce'].decode()
            info = decoded[b'info']
            info_hash = hashlib.sha1(bencode.bencode(decoded[b'info']))
            params = {
                'info_hash': info_hash.digest(),
                'port': 6881,
                'uploaded': 0,
                'downloaded': 0,
                'left': decoded[b'info'][b'length'],
                'compact': 1,
                'peer_id': ''.join(["x" for _ in range(20)])
            }
            r = requests.get(url, params=params)
            response = bencode.decode(r.content)
            peers = chunks(response[b'peers'], 6)
            for p in peers:
                l = [b for b in p]
                port = int.from_bytes(l[-2:], byteorder='big', signed=False)
                ip = ".".join(str(part) for part in l[:-2])
                print("{}:{}".format(ip, port))
    elif command == "handshake":
        file_path = sys.argv[2]
        peer_ip, peer_port = sys.argv[3].split(":")
        torrent = Torrent(file_path)
        connection, peer = torrent.handshake(peer_ip, int(peer_port))
        print("Peer ID:", peer.peer_id)
        connection.close()
    else:
        raise NotImplementedError(f"Unknown command {command}")


if __name__ == "__main__":
    main()
