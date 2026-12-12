"""Árvore Sintática Abstrata (AST) do subconjunto de Kotlin suportado.

Os nós carregam posição (linha/coluna) e, depois da análise de tipos, podem
receber atributos adicionais (tipo inferido, resolução de chamadas etc.).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .tokens import ParteExpressao, ParteTexto


class No:
    """Base de todos os nós: posição no código-fonte."""

    linha: int = 0
    coluna: int = 0

    def posicionar(self, linha: int, coluna: int) -> "No":
        self.linha = linha
        self.coluna = coluna
        return self


# ---------------------------------------------------------------------------
# Tipos
# ---------------------------------------------------------------------------
@dataclass
class TipoNo(No):
    nome: str
    argumentos: list["TipoNo"] = field(default_factory=list)
    anulavel: bool = False
    variancia: str | None = None  # "out", "in" ou "*"
    eh_funcao: bool = False
    parametros_funcao: list["TipoNo"] = field(default_factory=list)
    nomes_parametros_funcao: list[str | None] = field(default_factory=list)
    retorno_funcao: "TipoNo | None" = None

    def __str__(self) -> str:
        if self.eh_funcao:
            params = ", ".join(str(p) for p in self.parametros_funcao)
            base = f"({params}) -> {self.retorno_funcao}"
        else:
            base = self.nome
            if self.argumentos:
                base += "<" + ", ".join(str(a) for a in self.argumentos) + ">"
        return base + ("?" if self.anulavel else "")


@dataclass
class Parametro(No):
    nome: str
    tipo: TipoNo | None
    valor_padrao: No | None = None
    vararg: bool = False
    modificadores: list[str] = field(default_factory=list)


@dataclass
class ParametroGenerico(No):
    nome: str
    limite: TipoNo | None = None
    variancia: str | None = None


# ---------------------------------------------------------------------------
# Declarações
# ---------------------------------------------------------------------------
@dataclass
class Programa(No):
    declaracoes: list[No]
    pacote: str | None = None
    importacoes: list["Importacao"] = field(default_factory=list)


@dataclass
class Importacao(No):
    caminho: str
    alias: str | None = None


@dataclass
class DeclaracaoFuncao(No):
    nome: str
    parametros: list[Parametro]
    tipo_retorno: TipoNo | None
    corpo: "Bloco | None"
    expressao_corpo: No | None
    modificadores: list[str] = field(default_factory=list)
    genericos: list[ParametroGenerico] = field(default_factory=list)
    tipo_recebedor: TipoNo | None = None


@dataclass
class DeclaracaoVariavel(No):
    nome: str
    tipo: TipoNo | None
    inicializador: No | None
    mutavel: bool
    modificadores: list[str] = field(default_factory=list)
    delegado: No | None = None
    getter: No | None = None
    setter: "Bloco | None" = None
    eh_parametro_construtor: bool = False


@dataclass
class DeclaracaoDesestruturacao(No):
    nomes: list[str]
    tipos: list[TipoNo | None]
    inicializador: No
    mutavel: bool


@dataclass
class SuperTipo(No):
    tipo: TipoNo
    argumentos: list[No] | None = None


@dataclass
class EntradaEnum(No):
    nome: str
    argumentos: list[No] = field(default_factory=list)


@dataclass
class ConstrutorSecundario(No):
    parametros: list[Parametro]
    delegacao: No | None
    corpo: "Bloco"


@dataclass
class BlocoInit(No):
    corpo: "Bloco"


@dataclass
class DeclaracaoClasse(No):
    nome: str
    parametros_construtor: list[Parametro]
    supertipos: list[SuperTipo]
    membros: list[No]
    genericos: list[ParametroGenerico] = field(default_factory=list)
    modificadores: list[str] = field(default_factory=list)
    eh_interface: bool = False
    eh_data: bool = False
    eh_enum: bool = False
    eh_sealed: bool = False
    eh_objeto: bool = False
    eh_companion: bool = False
    eh_fun_interface: bool = False
    entradas_enum: list[EntradaEnum] = field(default_factory=list)


@dataclass
class AliasTipo(No):
    nome: str
    tipo: TipoNo


# ---------------------------------------------------------------------------
# Comandos
# ---------------------------------------------------------------------------
@dataclass
class Bloco(No):
    comandos: list[No]


@dataclass
class ExpressaoComando(No):
    expressao: No


@dataclass
class Atribuicao(No):
    alvo: No
    operador: str
    valor: No


@dataclass
class Se(No):
    condicao: No
    entao: No
    senao: No | None = None


@dataclass
class CondicaoQuando(No):
    tipo: str  # "valor", "em", "nao_em", "eh", "nao_eh"
    valor: Any  # No ou TipoNo


@dataclass
class EntradaQuando(No):
    condicoes: list[CondicaoQuando]
    corpo: No
    eh_else: bool = False


@dataclass
class Quando(No):
    sujeito: No | None
    entradas: list[EntradaQuando]


@dataclass
class Enquanto(No):
    condicao: No
    corpo: No


@dataclass
class FacaEnquanto(No):
    corpo: No
    condicao: No


@dataclass
class Para(No):
    nomes: list[str]
    tipos: list[TipoNo | None]
    iteravel: No
    corpo: No


@dataclass
class Retorne(No):
    expressao: No | None = None


@dataclass
class Quebre(No):
    rotulo: str | None = None


@dataclass
class Continue(No):
    rotulo: str | None = None


@dataclass
class Lance(No):
    expressao: No


@dataclass
class Captura(No):
    nome: str
    tipo: TipoNo
    corpo: Bloco


@dataclass
class Tente(No):
    corpo: Bloco
    capturas: list[Captura]
    finalmente: Bloco | None = None


@dataclass
class ComandoRotulado(No):
    rotulo: str
    comando: No


@dataclass
class ComandoVazio(No):
    pass


# ---------------------------------------------------------------------------
# Expressões
# ---------------------------------------------------------------------------
@dataclass
class Literal(No):
    valor: Any
    tipo_literal: str
    bruto: str = ""


@dataclass
class TextoInterpolado(No):
    partes: list[ParteTexto | ParteExpressao | No]


@dataclass
class Identificador(No):
    nome: str


@dataclass
class Este(No):
    pass


@dataclass
class Super(No):
    pass


@dataclass
class Binario(No):
    operador: str
    esquerda: No
    direita: No


@dataclass
class Unario(No):
    operador: str
    operando: No
    prefixo: bool = True


@dataclass
class Argumento(No):
    nome: str | None
    valor: No


@dataclass
class Chamada(No):
    funcao: No
    argumentos: list[Argumento]


@dataclass
class AcessoMembro(No):
    objeto: No
    nome: str
    seguro: bool = False


@dataclass
class Indexacao(No):
    objeto: No
    indice: No


@dataclass
class NaoNulo(No):
    expressao: No


@dataclass
class ConversaoAs(No):
    expressao: No
    tipo: TipoNo
    seguro: bool = False


@dataclass
class Elvis(No):
    esquerda: No
    direita: No


@dataclass
class Lambda(No):
    parametros: list[Parametro]
    corpo: Bloco
    tem_seta: bool = False


@dataclass
class Infixo(No):
    nome: str
    esquerda: No
    direita: No


@dataclass
class ReferenciaClasse(No):
    expressao: No
