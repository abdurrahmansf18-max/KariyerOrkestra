from pathlib import Path


class Depo:
    def __init__(self, kok):
        self.kok = Path(kok)
        self.profil_yolu = self.kok / 'profil/profil.json'
        self.taslak_yolu = self.kok / 'profil/taslak.json'
        self.fotograf_yolu = self.kok / 'profil/fotograf.png'

    def goreli(self, yol):
        return yol.resolve().relative_to(self.kok.resolve()).as_posix()
