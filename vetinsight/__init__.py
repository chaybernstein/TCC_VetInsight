"""Shim de pacote para executar o projeto direto do checkout.

Este diretório existe para permitir imports como ``vetinsight.api`` quando a
aplicação é iniciada a partir da raiz do repositório, por exemplo com:

    uvicorn vetinsight.api:app --reload

Em desenvolvimento, o código-fonte real continua em ``src/vetinsight``.
"""

from __future__ import annotations

from pathlib import Path
from pkgutil import extend_path

__path__ = extend_path(__path__, __name__)

src_package_dir = Path(__file__).resolve().parent.parent / "src" / "vetinsight"
if src_package_dir.exists():
    __path__.append(str(src_package_dir))
