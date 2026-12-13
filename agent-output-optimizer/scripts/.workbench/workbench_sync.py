"""Per-document editor leases and acknowledged handoffs; no browser-specific code."""
import secrets
import threading
import time


class WorkbenchHub:
    LEASE_SECONDS = 20

    def __init__(self, lock=None, clock=time.monotonic):
        self.lock = lock or threading.RLock()
        self.clock = clock
        self.sessions = {}
        self.documents = {}
        self.hotkey_error = ""

    def _document(self, path):
        return self.documents.setdefault(str(path).casefold(), {"owner": None, "ticket": None, "external": None})

    def _expire(self, document):
        if document["external"]:
            return  # The native window, not a throttled browser timer, owns this lease.
        owner = self.sessions.get(document["owner"])
        if owner and self.clock() - owner["heartbeat"] > self.LEASE_SECONDS:
            document["owner"] = None
        ticket = document["ticket"]
        if ticket and self.clock() > ticket["expires"]:
            document["owner"] = ticket["source"] if ticket["source"] in self.sessions else None
            document["ticket"] = None

    def register(self, target, document_id, client_id, external=False, ticket=None, pid=None, view_id=None):
        with self.lock:
            # Retried requests from one live view must not create competing writers.
            if view_id:
                for existing_token, existing in self.sessions.items():
                    if (existing.get('viewId') == view_id and existing['clientId'] == client_id
                            and str(existing['target']).casefold() == str(target).casefold()
                            and existing['external'] == external and not existing['released']):
                        existing['heartbeat'] = self.clock()
                        if pid is not None:existing['pid'] = pid
                        return existing_token
            token = secrets.token_hex(32)
            document = self._document(target)
            self._expire(document)
            reserved = document["ticket"]
            if reserved and ticket == reserved["id"]:
                document["owner"] = token
                document["ticket"] = None
            elif document["owner"] is None and not reserved and not document["external"]:
                document["owner"] = token
            self.sessions[token] = {"target": target, "documentId": document_id,
                                    "clientId": client_id, "external": external, "pid": pid,
                                    "appearanceClientId": client_id, "activated": 0,
                                    "viewId": view_id,
                                    "released": False,
                                    "heartbeat": self.clock(), "touched": time.time(), "commands": []}
            managed = document["external"]
            source_token = managed.get("source") if managed and ticket == managed["id"] else reserved.get("source") if reserved and ticket == reserved["id"] else None
            if external and source_token in self.sessions:
                self.sessions[token]["appearanceClientId"] = self.sessions[source_token]["appearanceClientId"]
            previous = self.sessions.get(managed["token"], {}) if managed else {}
            if external and managed and ticket == managed["id"] and (managed["token"] is None or previous.get("released") or previous.get("clientId") == client_id):
                managed["token"] = token
                if not managed["pending"] and not managed["error"] and not managed["closing"]:
                    document["owner"] = token
            return token

    def state(self, token, focused=False, visible=None):
        with self.lock:
            session = self.sessions[token]
            document = self._document(session["target"])
            self._expire(document)
            # 如果实际外部 Edge 已经关了，清理 external
            managed = document["external"]
            if managed and managed.get("closed"):
                document["external"] = None
                managed = None
            session["heartbeat"] = self.clock()
            session["focused"] = focused
            if visible is not None:
                session["visible"] = visible
            if focused:
                session["released"] = False
            if document["owner"] is None and not document["ticket"] and not document["external"] and not session["released"] and (focused or not session["external"]):
                document["owner"] = token
            commands, session["commands"] = session["commands"], []
            managed = document["external"]
            is_edge_open = bool(managed and not managed.get("closed"))
            can_edit = self.may_save(token)
            return {"editable": can_edit,
                    "ownerKind": "edge" if is_edge_open else "other",
                    "handoff": bool(document["ticket"]), "commands": commands,
                    "hotkeyError": self.hotkey_error,
                    "externalOpen": is_edge_open,
                    "transitionPending": bool(managed and managed["pending"]),
                    "transitionError": managed["error"] if managed else None}

    def may_save(self, token):
        with self.lock:
            session = self.sessions.get(token)
            if not session or session["released"]:
                return False
            managed = self._document(session["target"])["external"]
            if managed:
                return managed["token"] == token and not managed["pending"] and not managed["error"]
            return not session["external"]

    def _editable(self, document, token):
        return True

    def reserve(self, token):
        with self.lock:
            if not self.may_save(token):
                raise ValueError("另一窗口正在编辑，请先返回当前编辑窗口")
            session = self.sessions[token]
            ticket = secrets.token_hex(16)
            document = self._document(session["target"])
            document["ticket"] = {"id": ticket, "source": token, "expires": self.clock() + 15}
            document["owner"] = None
            return ticket

    def cancel(self, token):
        with self.lock:
            document = self._document(self.sessions[token]["target"])
            if document["ticket"] and document["ticket"]["source"] == token:
                document["ticket"] = None
                document["owner"] = token

    def release(self, token):
        with self.lock:
            session = self.sessions.get(token)
            if session:
                document = self._document(session["target"])
                if document["owner"] == token:
                    document["owner"] = None
                session["heartbeat"] = -1e12
                session["released"] = True

    def open_command(self, foreground_pid=None, ancestors=None, origin_hwnd=None):
        with self.lock:
            if not foreground_pid or ancestors is None:
                return False  # Never guess another AI host from a global recent token.
            candidates = []
            for token, session in self.sessions.items():
                if (session["external"] or session["released"] or not session.get("pid")
                        or session.get("visible") is False
                        or self.clock() - session["heartbeat"] >= self.LEASE_SECONDS):
                    continue
                if origin_hwnd and session.get("hostHwnd") not in (None, origin_hwnd):
                    continue
                if foreground_pid in ancestors(session["pid"]):
                    candidates.append((token, session))
            if not candidates:return False
            known = [pair for pair in candidates if origin_hwnd and pair[1].get("hostHwnd") == origin_hwnd]
            if known:
                candidates = known
            if len(candidates) > 1:
                focused = [pair for pair in candidates if pair[1].get("focused")]
                if len(focused) == 1:
                    candidates = focused
                elif not any(session["activated"] for _, session in candidates):
                    return False
            token, session = max(candidates, key=lambda pair:pair[1]["activated"])
            if origin_hwnd:session["openOriginHwnd"] = origin_hwnd
            if "open-edge" not in session["commands"]:
                session["commands"].append("open-edge")
            return True

    def activate(self, token, hwnd=None):
        with self.lock:
            if token in self.sessions:
                session = self.sessions[token]
                session["heartbeat"] = self.clock()
                session["activated"] = self.clock()
                session["visible"] = True
                if hwnd:
                    session["hostHwnd"] = hwnd
                    for other in self.sessions.values():
                        if other is not session and other.get("hostHwnd") == hwnd:
                            other["focused"] = False
                    session["focused"] = True
                if self.hotkey_error.startswith(("尚未连接","无法确认")):self.hotkey_error=""

    def adopt_external(self, token, ticket, body, expected):
        with self.lock:
            session=self.sessions[token]
            document=self._document(session["target"])
            if document["external"]:return
            source=document["owner"]
            if source==token or self.sessions.get(source,{}).get("external"):source=None
            document["external"]={"id":ticket,"source":source,"token":token,"body":body,"expected":expected,
                                  "pending":False,"error":None,"closing":False,"closed":False}
            document["owner"]=token

    def begin_external(self, token, body, expected):
        with self.lock:
            session = self.sessions[token]
            document = self._document(session["target"])
            if document["external"]:
                return document["external"]["id"]
            ticket = secrets.token_hex(16)
            document["external"] = {"id": ticket, "source": token, "token": None, "body": body,
                                    "expected": expected, "pending": True, "error": None,
                                    "closing": False, "closed": False}
            document["owner"] = None
            return ticket

    def external(self, path):
        with self.lock:
            value = self._document(path)["external"]
            return dict(value) if value else None

    def finish_external_save(self, path, ticket, error=None):
        with self.lock:
            document = self._document(path)
            value = document["external"]
            if not value or value["id"] != ticket:
                return
            value["pending"] = False
            value["error"] = error
            if value["closed"]:
                document["owner"] = value["source"]
                document["external"] = None
            elif not error and not value["closing"]:
                document["owner"] = value["token"]

    def request_close(self, ticket):
        with self.lock:
            for document in self.documents.values():
                value = document["external"]
                if value and value["id"] == ticket and not value["closed"]:
                    token = value["token"]
                    if token:
                        commands = self.sessions[token]["commands"]
                        if "close-edge" not in commands:
                            commands.append("close-edge")
                        return "client"
                    value["closing"] = True
                    return "native"
            return None

    def window_closed(self, ticket):
        with self.lock:
            for document in self.documents.values():
                value = document["external"]
                if value and value["id"] == ticket:
                    value["closed"] = True
                    value["closing"] = True
                    if value["token"]:
                        self.sessions[value["token"]]["released"] = True
                    document["owner"] = None
                    if not value["pending"]:
                        document["owner"] = value["source"]
                        document["external"] = None
                    return
