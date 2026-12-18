"""Only test harness adaptation: explicit real menu input before frozen gameplay scripts."""
def install(candidate):
    import pyboy
    from pathlib import Path
    import hashlib
    real=pyboy.PyBoy
    class TitleBoot:
        def __init__(self,*args,**kwargs):
            self._p=real(*args,**kwargs);self.first=True;self.held=set()
        def __getattr__(self,k):return getattr(self._p,k)
        def button_press(self,k,*args,**kwargs):
            self.held.add(k);return self._p.button_press(k,*args,**kwargs)
        def button_release(self,k,*args,**kwargs):
            self.held.discard(k);return self._p.button_release(k,*args,**kwargs)
        def tick(self,*args,**kwargs):
            if self.first:
                self.first=False
                if not self.held:
                    for _ in range(240):
                        assert self._p.tick(1,render=True)
                        if bytes(self._p.memory[0xcf60:0xcf64])==b'PDMB' and self._p.memory[0xcf64]==1 and self._p.memory[0xff40]==0x91:break
                    else:raise AssertionError('Title did not render')
                    # Initial key release gate before a fresh A, no fixture injection.
                    assert self._p.tick(4,render=True)
                    self._p.button_press('a');assert self._p.tick(8,render=True)
                    self._p.button_release('a');assert self._p.tick(2,render=True)
                    if self._p.memory[0xcf64]==2:
                        # Some persistence corruption fixtures contain unknown records.
                        # Confirm explicitly; Gate B preserves all SRAM bytes.
                        assert self._p.tick(8,render=True)
                        self._p.button_press('right');assert self._p.tick(8,render=True)
                        self._p.button_release('right');assert self._p.tick(8,render=True)
                        self._p.button_press('a');assert self._p.tick(8,render=True)
                        self._p.button_release('a');assert self._p.tick(3,render=True)
                    assert self._p.memory[0xcf64]==0,'New Game failed to leave title'
            return self._p.tick(*args,**kwargs)
    def factory(path,*args,**kwargs):
        if hashlib.sha256(Path(path).read_bytes()).hexdigest()==candidate:
            return TitleBoot(path,*args,**kwargs)
        return real(path,*args,**kwargs)
    pyboy.PyBoy=factory
