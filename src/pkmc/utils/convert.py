"""Structure format conversion utility."""

from ase.io import read, write


def any2xyz(input_path, output_path="model.xyz"):
    """Convert any ASE-readable structure to extxyz format."""
    atoms = read(input_path)
    write(output_path, atoms, format="extxyz")
    return output_path
