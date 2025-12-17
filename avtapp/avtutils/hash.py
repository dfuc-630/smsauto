import hashlib

def h4(w):
    h = hashlib.md5(w.encode('utf-8'))
    return h.hexdigest()
