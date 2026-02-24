"""Morse potential calculator wrapping TSASE."""

from ase.calculators.calculator import Calculator, all_changes


class Morse(Calculator):
    implemented_properties = ['energy', 'forces']

    def __init__(self, u0=0.7102, alpha=1.6047, r0=2.8970, rc=9.5, **kwargs):
        super().__init__(**kwargs)
        from tsase.calculators.morse.morse import morse as tsase_morse
        self.ts_morse = tsase_morse(u0=u0, alpha=alpha, r0=r0, rc=rc)

    def calculate(self, atoms=None, properties=['energy', 'forces'], system_changes=all_changes):
        Calculator.calculate(self, atoms, properties, system_changes)
        self.ts_morse.atoms = atoms
        self.ts_morse.calculate()
        self.results['energy'] = self.ts_morse.u
        self.results['forces'] = self.ts_morse.f
