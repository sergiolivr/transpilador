"""Erros do transpilador com localização e trecho do código-fonte."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Localizacao:
    linha: int
    coluna: int

    def __str__(self) -> str:
        return f"linha {self.linha}, coluna {self.coluna}"


class ErroTranspilacao(Exception):
    """Erro base, com fase, localização e trecho da linha."""

    fase = "transpilação"

    def __init__(
        self,
        mensagem: str,
        linha: int = 1,
        coluna: int = 1,
        codigo_fonte: str | None = None,
    ) -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.linha = linha
        self.coluna = coluna
        self.codigo_fonte = codigo_fonte

    def linha_fonte(self) -> str | None:
        if not self.codigo_fonte:
            return None
        linhas = self.codigo_fonte.splitlines()
        if 1 <= self.linha <= len(linhas):
            return linhas[self.linha - 1]
        return None

    def __str__(self) -> str:
        texto = f"[{self.fase}] linha {self.linha}, coluna {self.coluna}: {self.mensagem}"
        trecho = self.linha_fonte()
        if trecho is not None:
            texto += f"\n  {trecho}\n  {' ' * max(0, self.coluna - 1)}^"
        return texto


class ErroLexico(ErroTranspilacao):
    fase = "análise léxica"


class ErroSintatico(ErroTranspilacao):
    fase = "análise sintática"


class ErroSemantico(ErroTranspilacao):
    fase = "análise semântica"


class ErroGeracao(ErroTranspilacao):
    fase = "geração de código"
