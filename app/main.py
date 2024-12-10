from collections import OrderedDict
import json
import sys

import bencodepy as bencode
# import requests - available if you need it!

# Examples:
#
# - decode_bencode(b"5:hello") -> b"hello"
# - decode_bencode(b"10:hello12345") -> b"hello12345"
# def decode_bencode(bencoded_value):
#     if chr(bencoded_value[0]).isdigit():
#         first_colon_index = bencoded_value.find(b":")
#         if first_colon_index == -1:
#             raise ValueError("Invalid encoded value")
#         return bencoded_value[first_colon_index+1:]
#     elif chr(bencoded_value[0]) == "i":
#         delimiter_index = bencoded_value.find(b"e")
#         if delimiter_index == -1:
#             raise ValueError("Invalid encoded value")
#         return int(bencoded_value[1:delimiter_index])
#     else:
#         raise NotImplementedError("Only strings and integers are supported at the moment")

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
        with open(file_path, "rb") as torrent_file:
            decoded = bencode.decode(torrent_file.read())
            print('Tracker URL:', decoded[b'announce'].decode())
            print('Length:', decoded[b'info'][b'length'])
    else:
        raise NotImplementedError(f"Unknown command {command}")


if __name__ == "__main__":
    main()
