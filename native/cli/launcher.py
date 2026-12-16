"""Native executable entry point for the MVPC-X CLI.

Nuitka compiles this shim together with the full mvpc package into an ELF
runtime. The package's Python sources are also bundled as integrity inputs.
"""

from mvpc.cli import main


if __name__ == "__main__":
    main()
