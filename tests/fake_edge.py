from pathlib import Path

class FakeEdge:
    def __init__(self,profile,on_closed,log=print):
        self.file=Path(profile).parent/'opened-url'
        self.on_closed=on_closed
        self.tickets=set()
    def status(self):return {'open':bool(self.tickets),'ready':bool(self.tickets),'count':len(self.tickets)}
    def open(self,url,ticket,origin_hwnd=None):
        if ticket in self.tickets:return False
        self.tickets.add(ticket)
        self.file.write_text(url,encoding='utf-8')
        return True
    def close(self,ticket):
        if ticket in self.tickets:
            self.tickets.remove(ticket)
            self.on_closed(ticket)
    def focus(self,ticket):pass
    def foreground_ticket(self,hwnd):return None
    def adopt(self,ticket):return ticket in self.tickets
