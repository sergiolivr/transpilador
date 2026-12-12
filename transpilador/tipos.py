"""Modelo de tipos do subconjunto de Kotlin e operações auxiliares."""

from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Tipo:
    nome: str
    args: tuple["Tipo", ...] = ()
    anulavel: bool = False
    classe: str | None = None  # nome da classe do usuário, quando aplicável

    # ------------------------------------------------------------- construtores
    def com_anulavel(self, valor: bool = True) -> "Tipo":
        return replace(self, anulavel=valor)

    def sem_anulavel(self) -> "Tipo":
        return replace(self, anulavel=False)

    # ---------------------------------------------------------------- consultas
    @property
    def eh_primitivo(self) -> bool:
        return self.nome in {"Int", "Long", "Float", "Double", "Boolean", "Char"}

    @property
    def eh_numerico(self) -> bool:
        return self.nome in {"Int", "Long", "Float", "Double"}

    @property
    def eh_inteiro(self) -> bool:
        return self.nome in {"Int", "Long"}

    @property
    def eh_texto(self) -> bool:
        return self.nome == "String"

    @property
    def eh_funcao(self) -> bool:
        return self.nome == "Function"

    @property
    def eh_unidade(self) -> bool:
        return self.nome == "Unit"

    @property
    def eh_desconhecido(self) -> bool:
        return self.nome == "Desconhecido"

    @property
    def eh_nulo(self) -> bool:
        return self.nome == "Null"

    @property
    def eh_nada(self) -> bool:
        return self.nome == "Nothing"

    @property
    def eh_colecao(self) -> bool:
        return self.nome in {
            "List",
            "MutableList",
            "Set",
            "MutableSet",
            "Collection",
            "Iterable",
        }

    @property
    def eh_lista(self) -> bool:
        return self.nome in {"List", "MutableList", "Collection", "Iterable"}

    @property
    def eh_mapa(self) -> bool:
        return self.nome in {"Map", "MutableMap"}

    @property
    def eh_array(self) -> bool:
        return self.nome in {
            "Array",
            "IntArray",
            "LongArray",
            "FloatArray",
            "DoubleArray",
            "BooleanArray",
            "CharArray",
        }

    @property
    def eh_range(self) -> bool:
        return self.nome in {"Range", "IntRange", "CharRange", "LongRange"}

    @property
    def eh_classe_usuario(self) -> bool:
        return self.classe is not None

    # --------------------------------------------------------- função / elementos
    def parametros_funcao(self) -> tuple["Tipo", ...]:
        if not self.eh_funcao:
            return ()
        return self.args[:-1]

    def retorno_funcao(self) -> "Tipo":
        if not self.eh_funcao:
            return DESCONHECIDO
        return self.args[-1]

    def elemento(self) -> "Tipo":
        if self.eh_lista or self.nome in {"Set", "MutableSet"}:
            return self.args[0] if self.args else DESCONHECIDO
        if self.nome == "Array":
            return self.args[0] if self.args else DESCONHECIDO
        if self.nome == "IntArray":
            return T_INT
        if self.nome == "LongArray":
            return T_LONG
        if self.nome == "FloatArray":
            return T_FLOAT
        if self.nome == "DoubleArray":
            return T_DOUBLE
        if self.nome == "BooleanArray":
            return T_BOOLEAN
        if self.nome == "CharArray":
            return T_CHAR
        if self.eh_range:
            return self.args[0] if self.args else T_INT
        return DESCONHECIDO

    def chave(self) -> "Tipo":
        if self.eh_mapa and self.args:
            return self.args[0]
        return DESCONHECIDO

    def valor(self) -> "Tipo":
        if self.eh_mapa and len(self.args) > 1:
            return self.args[1]
        return DESCONHECIDO

    def __str__(self) -> str:
        if self.eh_funcao:
            params = ", ".join(str(p) for p in self.parametros_funcao())
            base = f"({params}) -> {self.retorno_funcao()}"
        else:
            base = self.nome
            if self.args:
                base += "<" + ", ".join(str(a) for a in self.args) + ">"
        return base + ("?" if self.anulavel else "")


# Tipos frequentes
DESCONHECIDO = Tipo("Desconhecido")
T_ANY = Tipo("Any")
T_NULL = Tipo("Null")
T_UNIT = Tipo("Unit")
T_NOTHING = Tipo("Nothing")
T_INT = Tipo("Int")
T_LONG = Tipo("Long")
T_FLOAT = Tipo("Float")
T_DOUBLE = Tipo("Double")
T_BOOLEAN = Tipo("Boolean")
T_CHAR = Tipo("Char")
T_STRING = Tipo("String")
T_INT_NULL = T_INT.com_anulavel()
T_STRING_NULL = T_STRING.com_anulavel()


def tipo_funcao(parametros: list[Tipo] | tuple[Tipo, ...], retorno: Tipo, anulavel: bool = False) -> Tipo:
    return Tipo("Function", tuple(parametros) + (retorno,), anulavel)


def tipo_lista(elemento: Tipo, mutavel: bool = False) -> Tipo:
    return Tipo("MutableList" if mutavel else "List", (elemento,))


def tipo_mapa(chave: Tipo, valor: Tipo, mutavel: bool = False) -> Tipo:
    return Tipo("MutableMap" if mutavel else "Map", (chave, valor))


def tipo_array(elemento: Tipo) -> Tipo:
    return Tipo("Array", (elemento,))


def tipo_range(elemento: Tipo) -> Tipo:
    if elemento.nome == "Char":
        return Tipo("CharRange", (elemento,))
    if elemento.nome == "Long":
        return Tipo("LongRange", (elemento,))
    return Tipo("IntRange", (elemento,))


def tipo_comum(a: Tipo, b: Tipo) -> Tipo:
    """Menor tipo comum aproximado entre duas expressões."""
    if a.eh_desconhecido:
        return b
    if b.eh_desconhecido:
        return a
    if a.eh_nulo:
        return b.com_anulavel()
    if b.eh_nulo:
        return a.com_anulavel()
    if a.eh_nada:
        return b
    if b.eh_nada:
        return a
    if a == b:
        return a
    if a.sem_anulavel() == b.sem_anulavel():
        return a.sem_anulavel().com_anulavel(a.anulavel or b.anulavel)

    # promoção numérica
    ordem = {"Int": 0, "Long": 1, "Float": 2, "Double": 3}
    if a.nome in ordem and b.nome in ordem:
        resultado = max(a.nome, b.nome, key=lambda n: ordem[n])
        base = {"Int": T_INT, "Long": T_LONG, "Float": T_FLOAT, "Double": T_DOUBLE}[resultado]
        return base.com_anulavel(a.anulavel or b.anulavel)

    # listas/arrays: comum dos elementos
    if a.eh_lista and b.eh_lista:
        return Tipo(a.nome, (tipo_comum(a.elemento(), b.elemento()),), a.anulavel or b.anulavel)
    if a.eh_array and b.eh_array:
        return Tipo("Array", (tipo_comum(a.elemento(), b.elemento()),), a.anulavel or b.anulavel)

    if a.eh_texto and b.eh_texto:
        return T_STRING.com_anulavel(a.anulavel or b.anulavel)
    if a.eh_texto or b.eh_texto:
        return T_ANY.com_anulavel(a.anulavel or b.anulavel)

    # hierarquia de classes do usuário: usa a primeira classe como aproximação
    if a.eh_classe_usuario:
        return a.com_anulavel(a.anulavel or b.anulavel)
    if b.eh_classe_usuario:
        return b.com_anulavel(a.anulavel or b.anulavel)

    return T_ANY.com_anulavel(a.anulavel or b.anulavel)


def tipo_de_nome(nome: str) -> Tipo:
    mapa = {
        "Int": T_INT,
        "Long": T_LONG,
        "Float": T_FLOAT,
        "Double": T_DOUBLE,
        "Boolean": T_BOOLEAN,
        "Char": T_CHAR,
        "String": T_STRING,
        "Unit": T_UNIT,
        "Any": T_ANY,
        "Nothing": T_NOTHING,
        "Null": T_NULL,
    }
    return mapa.get(nome, Tipo(nome))
