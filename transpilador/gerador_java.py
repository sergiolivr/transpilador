"""Geração de código Java a partir da AST tipada."""

from __future__ import annotations

import dataclasses
import re
from dataclasses import dataclass

from .analisador_tipos import (
    InfoChamada,
    InfoClasse,
    InfoFuncao,
    InfoLaco,
    InfoMembro,
    InfoPropriedade,
    ProgramaTipos,
)
from .ast_no import (
    AcessoMembro,
    AliasTipo,
    Argumento,
    Atribuicao,
    Binario,
    Bloco,
    BlocoInit,
    Captura,
    Chamada,
    ComandoRotulado,
    ComandoVazio,
    CondicaoQuando,
    ConstrutorSecundario,
    Continue,
    ConversaoAs,
    DeclaracaoClasse,
    DeclaracaoDesestruturacao,
    DeclaracaoFuncao,
    DeclaracaoVariavel,
    Elvis,
    EntradaQuando,
    Enquanto,
    Este,
    ExpressaoComando,
    FacaEnquanto,
    Identificador,
    Indexacao,
    Infixo,
    Lambda,
    Lance,
    Literal,
    NaoNulo,
    No,
    Para,
    Programa,
    Quando,
    Quebre,
    ReferenciaClasse,
    Retorne,
    Se,
    Super,
    Tente,
    TextoInterpolado,
    TipoNo,
    Unario,
)
from .erros import ErroGeracao
from .tipos import (
    DESCONHECIDO,
    T_ANY,
    T_BOOLEAN,
    T_CHAR,
    T_DOUBLE,
    T_FLOAT,
    T_INT,
    T_LONG,
    T_NOTHING,
    T_NULL,
    T_STRING,
    T_UNIT,
    Tipo,
    tipo_array,
    tipo_lista,
)

PALAVRAS_JAVA = {
    "abstract",
    "assert",
    "boolean",
    "break",
    "byte",
    "case",
    "catch",
    "char",
    "class",
    "const",
    "continue",
    "default",
    "do",
    "double",
    "else",
    "enum",
    "extends",
    "final",
    "finally",
    "float",
    "for",
    "goto",
    "if",
    "implements",
    "import",
    "instanceof",
    "int",
    "interface",
    "long",
    "native",
    "new",
    "package",
    "private",
    "protected",
    "public",
    "return",
    "short",
    "static",
    "strictfp",
    "super",
    "switch",
    "synchronized",
    "this",
    "throw",
    "throws",
    "transient",
    "try",
    "void",
    "volatile",
    "while",
    "true",
    "false",
    "null",
    "var",
    "record",
    "sealed",
    "permits",
    "yield",
}


def nome_java(nome: str) -> str:
    nome = nome.strip("`")
    nome = re.sub(r"[^0-9A-Za-z_]", "_", nome)
    if not nome:
        nome = "_"
    if nome[0].isdigit():
        nome = "_" + nome
    if nome in PALAVRAS_JAVA:
        nome += "_"
    return nome


@dataclass
class ResultadoGeracao:
    codigo: str
    nome_classe: str


class GeradorJava:
    def __init__(self, programa: Programa, info: ProgramaTipos, nome_classe: str = "Programa") -> None:
        self.programa = programa
        self.info = info
        self.nome_classe = nome_classe
        self.linhas: list[str] = []
        self.nivel = 0
        self.contador_temporarios = 0
        self.classe_atual: InfoClasse | None = None
        self.funcao_atual: InfoFuncao | None = None
        self.variaveis_capturadas: set[str] = set()
        self._ajustar_nome_classe()

    def _ajustar_nome_classe(self) -> None:
        nomes = set(self.info.classes.keys())
        if self.nome_classe in nomes:
            self.nome_classe = "ProgramaMain"
        # evita conflito com Kt (runtime) e com nomes de classes Java comuns
        if self.nome_classe == "Kt":
            self.nome_classe = "ProgramaKt"

    # ------------------------------------------------------------- escrita
    def _linha(self, texto: str = "") -> None:
        if texto:
            self.linhas.append("    " * self.nivel + texto)
        else:
            self.linhas.append("")

    def _temporario(self, prefixo: str = "tmp") -> str:
        self.contador_temporarios += 1
        return f"__{prefixo}{self.contador_temporarios}"

    def _erro(self, mensagem: str, no: No | None = None) -> ErroGeracao:
        linha = getattr(no, "linha", 1) if no is not None else 1
        coluna = getattr(no, "coluna", 1) if no is not None else 1
        return ErroGeracao(mensagem, linha, coluna, getattr(self.programa, "codigo_fonte", None))

    def _nome_getter(self, nome: str) -> str:
        nome = nome_java(nome)
        return "get" + (nome[:1].upper() + nome[1:] if nome else "")

    def _expr_argumento(self, argumento: No) -> str:
        if isinstance(argumento, Argumento):
            return self.expr_codigo(argumento.valor)
        return self.expr_codigo(argumento)

    # ------------------------------------------------------------- geração
    def gerar(self) -> ResultadoGeracao:
        self._linha("import java.io.*;");
        self._linha("import java.util.*;")
        self._linha("import java.util.function.*;")
        self._linha("import java.util.regex.*;")
        self._linha("import java.util.concurrent.*;")
        self._linha("import java.util.concurrent.atomic.*;")
        self._linha("import java.util.concurrent.locks.*;")
        self._linha()
        self._linha(f"public class {self.nome_classe} {{")
        self.nivel += 1

        # propriedades de topo
        for prop in self.info.propriedades.values():
            self._emitir_campo(prop, estatico=True)

        # funções de topo
        for funcoes in self.info.funcoes.values():
            for funcao in funcoes:
                self._emitir_funcao(funcao)

        # classes/objetos de topo
        for declaracao in self.programa.declaracoes:
            if isinstance(declaracao, DeclaracaoClasse):
                self._emitir_classe(declaracao)

        # ponto de entrada
        self._emitir_wrapper_main()

        self.nivel -= 1
        self._linha("}")
        return ResultadoGeracao("\n".join(self.linhas) + "\n", self.nome_classe)

    def _emitir_wrapper_main(self) -> None:
        candidatos = self.info.funcoes.get("main", [])
        if not candidatos:
            return
        for funcao in candidatos:
            if len(funcao.parametros) == 0:
                tem_main_args = any(
                    len(f.parametros) == 1
                    and (f.parametros[0].tipo.nome == "Array"
                         or f.parametros[0].tipo.nome.endswith("Array"))
                    for f in candidatos
                )
                if tem_main_args:
                    return
                self._linha()
                self._linha("public static void main(String[] args) {")
                self.nivel += 1
                self._linha("main();")
                self.nivel -= 1
                self._linha("}")
                return

    # ------------------------------------------------------------- tipos java
    def _nome_qualificado_classe(self, nome: str) -> str:
        info_classe = self.info.classes.get(nome)
        if info_classe is None:
            return nome_java(nome)
        if info_classe.pai:
            return self._nome_qualificado_classe(info_classe.pai) + "." + nome_java(info_classe.nome)
        return nome_java(info_classe.nome)

    def _tipo_tem_generico(self, tipo: Tipo | None) -> bool:
        if tipo is None:
            return False
        if tipo.nome in self.info.nomes_genericos:
            return True
        return any(self._tipo_tem_generico(a) for a in tipo.args)

    def _tipo_java(self, tipo: Tipo | None, boxed: bool = False) -> str:
        if tipo is None:
            return "Object"
        if tipo.eh_desconhecido or tipo.nome in {"Any", "Null", "Nothing"}:
            return "Object"
        if tipo.nome == "Unit":
            return "void" if not boxed else "Void"
        if tipo.nome == "Int":
            return "Integer" if (boxed or tipo.anulavel) else "int"
        if tipo.nome == "Long":
            return "Long" if (boxed or tipo.anulavel) else "long"
        if tipo.nome == "Float":
            return "Float" if (boxed or tipo.anulavel) else "float"
        if tipo.nome == "Double":
            return "Double" if (boxed or tipo.anulavel) else "double"
        if tipo.nome == "Boolean":
            return "Boolean" if (boxed or tipo.anulavel) else "boolean"
        if tipo.nome == "Char":
            return "Character" if (boxed or tipo.anulavel) else "char"
        if tipo.nome == "String":
            return "String"
        if tipo.eh_funcao:
            return self._tipo_funcao_java(tipo)
        if tipo.nome in {"List", "MutableList", "Collection", "Iterable"}:
            arg = self._tipo_java(tipo.args[0], boxed=True) if tipo.args else "Object"
            base = "Iterable" if tipo.nome == "Iterable" else ("Collection" if tipo.nome == "Collection" else "List")
            return f"{base}<{arg}>"
        if tipo.nome in {"Set", "MutableSet"}:
            arg = self._tipo_java(tipo.args[0], boxed=True) if tipo.args else "Object"
            return f"Set<{arg}>"
        if tipo.nome in {"Map", "MutableMap"}:
            chave = self._tipo_java(tipo.args[0], boxed=True) if len(tipo.args) > 0 else "Object"
            valor = self._tipo_java(tipo.args[1], boxed=True) if len(tipo.args) > 1 else "Object"
            return f"Map<{chave}, {valor}>"
        if tipo.nome == "Pair":
            a = self._tipo_java(tipo.args[0], boxed=True) if len(tipo.args) > 0 else "Object"
            b = self._tipo_java(tipo.args[1], boxed=True) if len(tipo.args) > 1 else "Object"
            return f"Kt.Pair<{a}, {b}>"
        if tipo.nome == "Triple":
            a = self._tipo_java(tipo.args[0], boxed=True) if len(tipo.args) > 0 else "Object"
            b = self._tipo_java(tipo.args[1], boxed=True) if len(tipo.args) > 1 else "Object"
            c = self._tipo_java(tipo.args[2], boxed=True) if len(tipo.args) > 2 else "Object"
            return f"Kt.Triple<{a}, {b}, {c}>"
        if tipo.nome == "Indexed":
            arg = self._tipo_java(tipo.args[0], boxed=True) if tipo.args else "Object"
            return f"Kt.Indexed<{arg}>"
        if tipo.nome == "Entry":
            chave = self._tipo_java(tipo.args[0], boxed=True) if len(tipo.args) > 0 else "Object"
            valor = self._tipo_java(tipo.args[1], boxed=True) if len(tipo.args) > 1 else "Object"
            return f"Map.Entry<{chave}, {valor}>"
        if tipo.nome == "Array":
            elemento = self._tipo_java(tipo.args[0], boxed=True) if tipo.args else "Object"
            return elemento + "[]"
        if tipo.nome in {"IntArray", "LongArray", "FloatArray", "DoubleArray", "BooleanArray", "CharArray"}:
            return {
                "IntArray": "int[]",
                "LongArray": "long[]",
                "FloatArray": "float[]",
                "DoubleArray": "double[]",
                "BooleanArray": "boolean[]",
                "CharArray": "char[]",
            }[tipo.nome]
        if tipo.nome in {"Range", "IntRange", "CharRange", "LongRange"}:
            return "Kt.Range"
        if tipo.nome == "Regex":
            return "Pattern"
        if tipo.nome == "ClassRef":
            return "Class<?>"
        if tipo.nome in {"Comparable"}:
            arg = self._tipo_java(tipo.args[0], boxed=True) if tipo.args else "Object"
            return f"Comparable<{arg}>"
        if tipo.nome in {"AutoCloseable", "Runnable", "Serializable", "Closeable", "Thread", "AtomicInteger", "ReentrantLock"}:
            return tipo.nome
        # classe do usuário: usa o nome simples (as classes são aninhadas)
        if tipo.classe is not None:
            return self._nome_qualificado_classe(tipo.classe)
        nome = tipo.nome.split(".")[-1]
        if tipo.args:
            args = ", ".join(self._tipo_java(a, boxed=True) for a in tipo.args)
            return f"{nome_java(nome)}<{args}>"
        return nome_java(nome)

    def _tipo_funcao_java(self, tipo: Tipo) -> str:
        params = [self._tipo_java(p, boxed=True) for p in tipo.parametros_funcao()]
        retorno = tipo.retorno_funcao()
        ret_java = self._tipo_java(retorno, boxed=True)
        if len(params) == 0:
            if retorno.eh_unidade:
                return "Runnable"
            return f"Kt.F0<{ret_java}>"
        if len(params) == 1:
            if retorno.eh_unidade:
                return f"Kt.Act1<{params[0]}>"
            if retorno.nome == "Boolean":
                return f"Kt.Pred1<{params[0]}>"
            return f"Kt.F1<{params[0]}, {ret_java}>"
        if len(params) == 2:
            if retorno.eh_unidade:
                return f"Kt.Act2<{params[0]}, {params[1]}>"
            return f"Kt.F2<{params[0]}, {params[1]}, {ret_java}>"
        if len(params) == 3:
            if retorno.eh_unidade:
                return f"Kt.Act3<{params[0]}, {params[1]}, {params[2]}>"
            return f"Kt.F3<{params[0]}, {params[1]}, {params[2]}, {ret_java}>"
        return "Object"

    def _tipo_java_boxed(self, tipo: Tipo | None) -> str:
        return self._tipo_java(tipo, boxed=True)

    def _tipo_instanceof(self, tipo: Tipo | None) -> str:
        if tipo is None or tipo.eh_desconhecido:
            return "Object"
        if tipo.eh_primitivo:
            return self._tipo_java(tipo, boxed=True)
        if tipo.eh_lista:
            return "List"
        if tipo.nome in {"Set", "MutableSet"}:
            return "Set"
        if tipo.eh_mapa:
            return "Map"
        if tipo.eh_array:
            return "Object[]"
        if tipo.nome in {"Pair", "Triple", "Indexed"}:
            return f"Kt.{tipo.nome}"
        if tipo.eh_funcao:
            return "Object"
        return self._tipo_java(tipo)

    # ------------------------------------------------------------- campos
    def _emitir_campo(
        self,
        prop: InfoPropriedade,
        estatico: bool = False,
        dentro_classe: bool = False,
        com_inicializador: bool = True,
    ) -> None:
        if prop.declaracao is not None:
            if getattr(prop.declaracao, "delegado", None) is not None:
                raise self._erro(
                    f"propriedade delegada '{prop.nome}' não é suportada na geração de Java",
                    prop.declaracao,
                )
            if getattr(prop.declaracao, "getter", None) is not None:
                raise self._erro(
                    f"getter personalizado da propriedade '{prop.nome}' não é suportado",
                    prop.declaracao,
                )
        tipo = prop.tipo if not prop.tipo.eh_desconhecido else DESCONHECIDO
        tipo_java = self._tipo_java(tipo)
        if tipo_java == "void":
            tipo_java = "Object"
        modificadores = []
        if estatico or prop.eh_estatica:
            modificadores.append("static")
        if not prop.mutavel:
            modificadores.append("final")
        visibilidade = "private" if prop.declaracao is not None and "private" in prop.declaracao.modificadores else "public"
        modificadores.insert(0, visibilidade)

        nome = nome_java(prop.nome)
        inicializador = ""
        if prop.inicializador is not None and com_inicializador:
            inicializador = " = " + self.expr_codigo(prop.inicializador)
        elif not prop.mutavel:
            # campo final sem inicializador: será atribuído no construtor
            inicializador = ""
        prefixo = " ".join(modificadores)
        self._linha(f"{prefixo} {tipo_java} {nome}{inicializador};")

    # ------------------------------------------------------------- funções
    def _emitir_funcao(self, funcao: InfoFuncao, estatico: bool = False) -> None:
        declaracao = funcao.declaracao
        if declaracao is None:
            return
        if funcao.tipo_recebedor is not None:
            raise self._erro(
                f"função de extensão '{funcao.nome}' não é suportada na geração de Java",
                declaracao,
            )
        self.funcao_atual = funcao
        raiz_corpo = declaracao.corpo if declaracao.corpo is not None else declaracao.expressao_corpo
        self.variaveis_capturadas = self._calcular_variaveis_capturadas(raiz_corpo)
        visibilidade = "public"
        for mod in ("private", "protected", "public"):
            if mod in declaracao.modificadores:
                visibilidade = mod
                break
        if "internal" in declaracao.modificadores:
            visibilidade = "public"

        partes = [visibilidade]
        if estatico or funcao.eh_estatico or funcao.classe is None:
            partes.append("static")
        if "abstract" in declaracao.modificadores or declaracao.corpo is None and declaracao.expressao_corpo is None:
            if funcao.classe and self.info.classes.get(funcao.classe) and self.info.classes[funcao.classe].eh_interface:
                partes = [visibilidade]
            else:
                partes.append("abstract")
        if funcao.classe and self.info.classes.get(funcao.classe) and self.info.classes[funcao.classe].eh_interface and declaracao.corpo is not None:
            partes.append("default")

        genericos = self._genericos_java(funcao.genericos)
        retorno = self._tipo_java(funcao.retorno)
        if retorno == "void" and declaracao.expressao_corpo is not None:
            retorno = "void"
        params = self._parametros_java(funcao.parametros)
        assinatura = f"{' '.join(partes)} {genericos}{retorno} {nome_java(funcao.nome)}({params})"
        assinatura = assinatura.replace("  ", " ")

        sem_corpo = declaracao.corpo is None and declaracao.expressao_corpo is None
        if sem_corpo:
            if "override" in declaracao.modificadores:
                self._linha("@Override")
            self._linha(assinatura + ";")
            self._linha()
            self.funcao_atual = None
            return

        if "override" in declaracao.modificadores:
            self._linha("@Override")
        self._linha(assinatura + " {")
        self.nivel += 1
        if declaracao.corpo is not None:
            for comando in declaracao.corpo.comandos:
                self._comando(comando)
        elif declaracao.expressao_corpo is not None:
            if funcao.retorno.eh_unidade:
                self._linha(self.expr_codigo(declaracao.expressao_corpo) + ";")
            else:
                self._linha("return " + self.expr_codigo(declaracao.expressao_corpo) + ";")
        self.nivel -= 1
        self._linha("}")
        self._linha()
        self.funcao_atual = None
        self.variaveis_capturadas = set()

    def _genericos_java(self, genericos: list) -> str:
        if not genericos:
            return ""
        partes = []
        for g in genericos:
            nome = nome_java(g.nome)
            if g.limite is not None:
                limite = self._tipo_java(self._mapear_tipo_simples(g.limite))
                partes.append(f"{nome} extends {limite}")
            else:
                partes.append(nome)
        return "<" + ", ".join(partes) + "> "

    def _mapear_tipo_simples(self, no: TipoNo) -> Tipo:
        # reutiliza o mapeador do analisador; os tipos já foram resolvidos no
        # caminho normal, mas generics podem precisar de conversão pontual.
        if no.eh_funcao:
            from .tipos import tipo_funcao
            return tipo_funcao(
                [self._mapear_tipo_simples(p) for p in no.parametros_funcao],
                self._mapear_tipo_simples(no.retorno_funcao),
            )
        nome = no.nome.split(".")[-1]
        mapa = {
            "Int": T_INT, "Long": T_LONG, "Float": T_FLOAT, "Double": T_DOUBLE,
            "Boolean": T_BOOLEAN, "Char": T_CHAR, "String": T_STRING,
            "Any": T_ANY, "Unit": T_UNIT,
        }
        if nome in mapa:
            return mapa[nome].com_anulavel(no.anulavel)
        if nome in {"List", "MutableList", "Collection", "Iterable"}:
            arg = self._mapear_tipo_simples(no.argumentos[0]) if no.argumentos else DESCONHECIDO
            return Tipo(nome, (arg,), no.anulavel)
        if nome in {"Set", "MutableSet"}:
            arg = self._mapear_tipo_simples(no.argumentos[0]) if no.argumentos else DESCONHECIDO
            return Tipo(nome, (arg,), no.anulavel)
        if nome in {"Map", "MutableMap"}:
            a = self._mapear_tipo_simples(no.argumentos[0]) if no.argumentos else DESCONHECIDO
            b = self._mapear_tipo_simples(no.argumentos[1]) if len(no.argumentos) > 1 else DESCONHECIDO
            return Tipo(nome, (a, b), no.anulavel)
        if nome == "Array" and no.argumentos:
            return tipo_array(self._mapear_tipo_simples(no.argumentos[0])).com_anulavel(no.anulavel)
        return Tipo(nome, (), no.anulavel, classe=nome if nome in self.info.classes else None)

    def _parametros_java(self, parametros: list) -> str:
        partes = []
        for p in parametros:
            tipo = p.tipo if not p.tipo.eh_desconhecido else DESCONHECIDO
            tipo_java = self._tipo_java(tipo)
            if tipo_java == "void":
                tipo_java = "Object"
            nome = nome_java(p.nome)
            if p.vararg:
                partes.append(f"{tipo_java}... {nome}")
            else:
                partes.append(f"{tipo_java} {nome}")
        return ", ".join(partes)

    # ------------------------------------------------------------- classes
    def _emitir_classe(self, declaracao: DeclaracaoClasse) -> None:
        classe = self.info.classes.get(declaracao.nome)
        if classe is None:
            return
        self.classe_atual = classe

        if declaracao.eh_enum:
            self._emitir_enum(declaracao, classe)
            self.classe_atual = None
            return

        partes = ["public", "static"]
        if declaracao.eh_interface:
            partes.append("interface")
        elif declaracao.eh_objeto:
            partes.append("class")
        else:
            if declaracao.eh_data:
                partes.append("final")
            elif declaracao.eh_sealed:
                partes.append("abstract")
            elif not ({"open", "abstract"} & set(declaracao.modificadores)):
                partes.append("final")
            partes.append("class")

        nome = nome_java(declaracao.nome)
        genericos = self._genericos_java(declaracao.genericos).strip()
        cabeca = f"{' '.join(partes)} {nome}{genericos}"

        extends, implements = self._supertypes_java(declaracao, classe)
        if extends:
            cabeca += f" extends {extends}"
        if implements:
            cabeca += f" implements {', '.join(implements)}"

        if declaracao.eh_fun_interface:
            self._linha("@FunctionalInterface")
        self._linha(cabeca + " {")
        self.nivel += 1

        if declaracao.eh_objeto:
            self._emitir_corpo_objeto(declaracao, classe)
        elif declaracao.eh_interface:
            self._emitir_corpo_interface(declaracao, classe)
        else:
            self._emitir_corpo_classe(declaracao, classe)

        self.nivel -= 1
        self._linha("}")
        self._linha()
        self.classe_atual = None

    def _supertypes_java(self, declaracao: DeclaracaoClasse, classe: InfoClasse) -> tuple[str | None, list[str]]:
        extends = None
        implements: list[str] = []
        for supertipo in declaracao.supertipos:
            nome = supertipo.tipo.nome.split(".")[-1]
            info_super = self.info.classes.get(nome)
            tipo_super = Tipo(
                nome,
                tuple(self._mapear_tipo_simples(a) for a in supertipo.tipo.argumentos),
                supertipo.tipo.anulavel,
                classe=nome if info_super else None,
            )
            texto = self._tipo_java(tipo_super)
            if declaracao.eh_interface:
                implements.append(texto)
                continue
            if info_super is not None and info_super.eh_interface:
                implements.append(texto)
            elif info_super is not None or supertipo.argumentos is not None:
                if extends is None:
                    extends = texto
                else:
                    implements.append(texto)
            elif nome in {"Comparable", "AutoCloseable", "Runnable", "Serializable", "Closeable"}:
                implements.append(texto)
            else:
                if extends is None:
                    extends = texto
                else:
                    implements.append(texto)
        return extends, implements

    def _emitir_enum(self, declaracao: DeclaracaoClasse, classe: InfoClasse) -> None:
        nome = nome_java(declaracao.nome)
        self._linha(f"public enum {nome} {{")
        self.nivel += 1
        entradas = []
        for entrada in declaracao.entradas_enum:
            args = ", ".join(self._expr_argumento(a) for a in entrada.argumentos)
            entradas.append(nome_java(entrada.nome) + (f"({args})" if entrada.argumentos else ""))
        if entradas:
            self._linha(", ".join(entradas) + (";" if declaracao.membros else ""))
        for membro in declaracao.membros:
            self._emitir_membro_classe(membro, classe)
        self.nivel -= 1
        self._linha("}")
        self._linha()

    def _emitir_corpo_interface(self, declaracao: DeclaracaoClasse, classe: InfoClasse) -> None:
        for membro in declaracao.membros:
            if isinstance(membro, DeclaracaoVariavel):
                # propriedade de interface: getter abstrato
                prop = classe.propriedades.get(membro.nome)
                tipo = prop.tipo if prop else DESCONHECIDO
                self._linha(f"{self._tipo_java(tipo)} {self._nome_getter(membro.nome)}();")
            elif isinstance(membro, DeclaracaoFuncao):
                info_funcao = self._buscar_funcao(classe, membro.nome)
                if info_funcao:
                    self._emitir_funcao(info_funcao)
            elif isinstance(membro, DeclaracaoClasse) and membro.eh_companion:
                self._emitir_membros_companion(membro, classe)

    def _emitir_corpo_objeto(self, declaracao: DeclaracaoClasse, classe: InfoClasse) -> None:
        for membro in declaracao.membros:
            self._emitir_membro_classe(membro, classe, estatico=True)

    def _emitir_corpo_classe(self, declaracao: DeclaracaoClasse, classe: InfoClasse) -> None:
        # campos das propriedades
        for prop in classe.propriedades.values():
            if prop.declaracao is not None and getattr(prop.declaracao, "tipo_recebedor", None) is not None:
                raise self._erro(
                    f"propriedade de extensão '{prop.nome}' não é suportada",
                    prop.declaracao,
                )
            self._emitir_campo(
                prop,
                estatico=prop.eh_estatica,
                dentro_classe=True,
                com_inicializador=prop.eh_estatica,
            )

        # construtor primário
        self._emitir_construtor_primario(declaracao, classe)

        # construtores secundários
        for membro in declaracao.membros:
            if isinstance(membro, ConstrutorSecundario):
                self._emitir_construtor_secundario(membro, classe)

        # getters que implementam propriedades de interfaces
        for prop in classe.propriedades.values():
            if prop.override and self._nome_getter(prop.nome) not in classe.metodos:
                self._linha("@Override")
                self._linha(
                    f"public {self._tipo_java(prop.tipo)} {self._nome_getter(prop.nome)}() {{"
                )
                self.nivel += 1
                self._linha(f"return {nome_java(prop.nome)};")
                self.nivel -= 1
                self._linha("}")
                self._linha()

        # métodos, init e classes aninhadas
        for membro in declaracao.membros:
            if isinstance(membro, DeclaracaoFuncao):
                info_funcao = self._buscar_funcao(classe, membro.nome)
                if info_funcao:
                    self._emitir_funcao(info_funcao)
            elif isinstance(membro, DeclaracaoClasse):
                if membro.eh_companion:
                    self._emitir_membros_companion(membro, classe)
                else:
                    self._emitir_classe(membro)

        if classe.eh_data:
            self._emitir_metodos_data(classe)

    def _emitir_membros_companion(self, declaracao: DeclaracaoClasse, classe_externa: InfoClasse) -> None:
        info_companion = self.info.classes.get(declaracao.nome)
        if info_companion is None:
            return
        for membro in declaracao.membros:
            self._emitir_membro_classe(membro, info_companion, estatico=True)

    def _emitir_membro_classe(self, membro: No, classe: InfoClasse, estatico: bool = False) -> None:
        if isinstance(membro, DeclaracaoFuncao):
            info_funcao = self._buscar_funcao(classe, membro.nome)
            if info_funcao:
                self._emitir_funcao(info_funcao, estatico=estatico or info_funcao.eh_estatico)
        elif isinstance(membro, DeclaracaoVariavel):
            prop = classe.propriedades.get(membro.nome)
            if prop:
                self._emitir_campo(prop, estatico=estatico or prop.eh_estatica, dentro_classe=True)
            elif estatico:
                # campo de companion não registrado na classe externa
                tipo = getattr(membro, "tipo", DESCONHECIDO)
                ini = ""
                if membro.inicializador is not None:
                    ini = " = " + self.expr_codigo(membro.inicializador)
                self._linha(f"public static {self._tipo_java(tipo)} {nome_java(membro.nome)}{ini};")
        elif isinstance(membro, DeclaracaoClasse):
            if membro.eh_companion:
                self._emitir_membros_companion(membro, classe)
            else:
                self._emitir_classe(membro)
        elif isinstance(membro, BlocoInit):
            pass  # tratado no construtor

    def _buscar_funcao(self, classe: InfoClasse, nome: str) -> InfoFuncao | None:
        opcoes = classe.metodos.get(nome, [])
        return opcoes[0] if opcoes else None

    def _emitir_construtor_primario(self, declaracao: DeclaracaoClasse, classe: InfoClasse) -> None:
        tem_corpo = bool(declaracao.parametros_construtor)
        tem_init = any(isinstance(m, BlocoInit) for m in declaracao.membros)
        tem_inicializador = any(
            isinstance(m, DeclaracaoVariavel) and m.inicializador is not None
            for m in declaracao.membros
        )
        if not (tem_corpo or tem_init or tem_inicializador):
            return

        params = [p for p in classe.parametros]
        assinatura = ", ".join(
            f"{self._tipo_java(p.tipo)} {nome_java(p.nome)}" for p in params
        )
        self._linha(f"public {nome_java(declaracao.nome)}({assinatura}) {{")
        self.nivel += 1

        super_args = None
        super_nome = None
        for supertipo in declaracao.supertipos:
            if supertipo.argumentos is not None:
                nome_super = supertipo.tipo.nome.split(".")[-1]
                info_super = self.info.classes.get(nome_super)
                if info_super is None or not info_super.eh_interface:
                    super_args = supertipo.argumentos
                    super_nome = nome_super
                    break
        if super_args is not None:
            self._linha("super(" + ", ".join(self._expr_argumento(a) for a in super_args) + ");")

        # atribui propriedades do construtor primário
        for parametro in declaracao.parametros_construtor:
            if "val" in parametro.modificadores or "var" in parametro.modificadores:
                self._linha(f"this.{nome_java(parametro.nome)} = {nome_java(parametro.nome)};")

        # inicializadores de propriedades e blocos init, na ordem textual
        for membro in declaracao.membros:
            if isinstance(membro, DeclaracaoVariavel):
                if membro.inicializador is not None and membro.nome not in {p.nome for p in classe.parametros}:
                    if getattr(membro, "delegado", None) is not None:
                        raise self._erro(
                            f"propriedade delegada '{membro.nome}' não é suportada",
                            membro,
                        )
                    self._linha(f"this.{nome_java(membro.nome)} = {self.expr_codigo(membro.inicializador)};")
            elif isinstance(membro, BlocoInit):
                for comando in membro.corpo.comandos:
                    self._comando(comando)

        self.nivel -= 1
        self._linha("}")
        self._linha()

    def _emitir_construtor_secundario(self, construtor: ConstrutorSecundario, classe: InfoClasse) -> None:
        params = []
        for p in construtor.parametros:
            tipo = self._mapear_tipo_simples(p.tipo) if p.tipo else DESCONHECIDO
            params.append(f"{self._tipo_java(tipo)} {nome_java(p.nome)}")
        self._linha(f"public {nome_java(classe.nome)}({', '.join(params)}) {{")
        self.nivel += 1
        if construtor.delegacao is not None and isinstance(construtor.delegacao, Chamada):
            nome = getattr(construtor.delegacao.funcao, "nome", "this")
            args = ", ".join(self.expr_codigo(a.valor) for a in construtor.delegacao.argumentos)
            self._linha(f"{nome}({args});")
        for comando in construtor.corpo.comandos:
            self._comando(comando)
        self.nivel -= 1
        self._linha("}")
        self._linha()

    def _emitir_metodos_data(self, classe: InfoClasse) -> None:
        props = list(classe.propriedades.values())
        nome = nome_java(classe.nome)
        metodos = set(classe.metodos.keys())
        if "toString" not in metodos:
            self._linha("@Override")
            self._linha("public String toString() {")
            self.nivel += 1
            partes = []
            for prop in props:
                n = nome_java(prop.nome)
                partes.append(f'"{prop.nome}=" + {n}')
            if partes:
                corpo = f'"{nome}(" + ' + ' + ", " + '.join(partes) + ' + ")"'
            else:
                corpo = f'"{nome}()"'
            self._linha(f"return {corpo};")
            self.nivel -= 1
            self._linha("}")
            self._linha()
        if "equals" not in metodos:
            self._linha("@Override")
            self._linha("public boolean equals(Object o) {")
            self.nivel += 1
            self._linha("if (this == o) return true;")
            self._linha(f"if (!(o instanceof {nome})) return false;")
            self._linha(f"{nome} that = ({nome}) o;")
            condicoes = " && ".join(
                f"Objects.equals({nome_java(p.nome)}, that.{nome_java(p.nome)})" for p in props
            )
            self._linha(f"return {condicoes or 'true'};")
            self.nivel -= 1
            self._linha("}")
            self._linha()
        if "hashCode" not in metodos:
            self._linha("@Override")
            self._linha("public int hashCode() {")
            self.nivel += 1
            args = ", ".join(nome_java(p.nome) for p in props)
            self._linha(f"return Objects.hash({args});")
            self.nivel -= 1
            self._linha("}")
            self._linha()
        if "copy" not in metodos:
            params = ", ".join(
                f"{self._tipo_java(p.tipo)} {nome_java(p.nome)}" for p in props
            )
            self._linha(f"public {nome} copy({params}) {{")
            self.nivel += 1
            args = ", ".join(nome_java(p.nome) for p in props)
            self._linha(f"return new {nome}({args});")
            self.nivel -= 1
            self._linha("}")
            self._linha()
        for i, prop in enumerate(props, 1):
            if f"component{i}" in metodos:
                continue
            self._linha(f"public {self._tipo_java(prop.tipo)} component{i}() {{")
            self.nivel += 1
            self._linha(f"return {nome_java(prop.nome)};")
            self.nivel -= 1
            self._linha("}")
            self._linha()

    # ------------------------------------------------------------- comandos
    def _bloco(self, bloco: Bloco) -> None:
        if not bloco.comandos:
            self._linha("{}")
            return
        self._linha("{")
        self.nivel += 1
        for comando in bloco.comandos:
            self._comando(comando)
        self.nivel -= 1
        self._linha("}")

    def _comando_como_bloco(self, no: No) -> None:
        if isinstance(no, Bloco):
            self._bloco(no)
            return
        self._linha("{")
        self.nivel += 1
        self._comando(no)
        self.nivel -= 1
        self._linha("}")

    def _comando(self, no: No) -> None:
        if isinstance(no, Bloco):
            self._bloco(no)
        elif isinstance(no, DeclaracaoVariavel):
            self._declaracao_variavel(no)
        elif isinstance(no, DeclaracaoDesestruturacao):
            self._declaracao_desestruturacao(no)
        elif isinstance(no, ExpressaoComando):
            self._expressao_comando(no)
        elif isinstance(no, Atribuicao):
            self._atribuicao(no)
        elif isinstance(no, Se):
            self._se_comando(no)
        elif isinstance(no, Quando):
            self._quando_comando(no)
        elif isinstance(no, Enquanto):
            self._linha(f"while ({self.expr_codigo(no.condicao)}) {{")
            self.nivel += 1
            self._comando(no.corpo)
            self.nivel -= 1
            self._linha("}")
        elif isinstance(no, FacaEnquanto):
            self._linha("do {")
            self.nivel += 1
            self._comando(no.corpo)
            self.nivel -= 1
            self._linha(f"}} while ({self.expr_codigo(no.condicao)});")
        elif isinstance(no, Para):
            self._para(no)
        elif isinstance(no, Retorne):
            if no.expressao is None:
                self._linha("return;")
            else:
                self._linha("return " + self.expr_codigo(no.expressao) + ";")
        elif isinstance(no, Quebre):
            self._linha("break" + (f" {nome_java(no.rotulo)}" if no.rotulo else "") + ";")
        elif isinstance(no, Continue):
            self._linha("continue" + (f" {nome_java(no.rotulo)}" if no.rotulo else "") + ";")
        elif isinstance(no, Lance):
            self._linha("throw " + self.expr_codigo(no.expressao) + ";")
        elif isinstance(no, Tente):
            self._tente_comando(no)
        elif isinstance(no, ComandoRotulado):
            self._linha(nome_java(no.rotulo) + ":")
            self._comando(no.comando)
        elif isinstance(no, ComandoVazio):
            self._linha(";")
        elif isinstance(no, DeclaracaoFuncao):
            raise self._erro(
                f"função local '{no.nome}' não é suportada na geração de Java",
                no,
            )
        elif isinstance(no, (ConstrutorSecundario, BlocoInit)):
            return
        else:
            self._linha("/* comando não gerado: " + type(no).__name__ + " */")

    def _declaracao_variavel(self, no: DeclaracaoVariavel) -> None:
        if no.delegado is not None:
            raise self._erro(f"propriedade delegada '{no.nome}' não é suportada", no)
        if no.getter is not None or no.setter is not None:
            raise self._erro(f"acessores personalizados de '{no.nome}' não são suportados", no)
        tipo = getattr(no, "tipo", DESCONHECIDO)
        capturada = no.nome in self.variaveis_capturadas
        if capturada:
            if no.inicializador is None:
                tipo_base = self._tipo_java(tipo)
                if tipo_base in {"Object", "void"}:
                    tipo_base = "Object"
                self._linha(f"final {tipo_base}[] {nome_java(no.nome)} = new {tipo_base}[1];")
                return
            tipo_base = self._tipo_java(tipo)
            if tipo_base in {"Object", "void"}:
                tipo_base = "Object"
            valor = self._expr_convertido(no.inicializador, tipo if tipo is not None else DESCONHECIDO)
            self._linha(f"final {tipo_base}[] {nome_java(no.nome)} = {{{valor}}};")
            return
        final = "" if no.mutavel else "final "
        if no.inicializador is None:
            tipo_java = self._tipo_java(tipo)
            if tipo_java == "void":
                tipo_java = "Object"
            self._linha(f"{tipo_java} {nome_java(no.nome)};")
            return
        if tipo is None or tipo.eh_desconhecido or self._tipo_tem_generico(tipo):
            tipo_decl = "var"
            codigo_valor = self.expr_codigo(no.inicializador)
        else:
            tipo_decl = self._tipo_java(tipo)
            if tipo_decl == "void":
                tipo_decl = "Object"
            codigo_valor = self._expr_convertido(no.inicializador, tipo)
        self._linha(f"{final}{tipo_decl} {nome_java(no.nome)} = {codigo_valor};")

    def _declaracao_desestruturacao(self, no: DeclaracaoDesestruturacao) -> None:
        tipo_inic = getattr(no.inicializador, "tipo", DESCONHECIDO)
        tipos = getattr(no, "tipos_componentes", [DESCONHECIDO] * len(no.nomes))
        codigo_inic = self.expr_codigo(no.inicializador)
        temp = None
        if len(no.nomes) > 1:
            temp = self._temporario("des")
            self._linha(f"var {temp} = {codigo_inic};")
        for i, nome in enumerate(no.nomes):
            tipo = tipos[i] if i < len(tipos) else DESCONHECIDO
            base = temp or codigo_inic
            if tipo_inic.nome == "Pair":
                acesso = ".first" if i == 0 else ".second"
            elif tipo_inic.nome == "Indexed":
                acesso = ".index" if i == 0 else ".value"
            elif tipo_inic.eh_classe_usuario:
                acesso = f".component{i + 1}()"
            elif tipo_inic.nome == "Triple":
                acesso = [".first", ".second", ".third"][i] if i < 3 else ""
            else:
                acesso = f".get({i})"
            self._linha(f"{self._tipo_java(tipo)} {nome_java(nome)} = {base}{acesso};")

    def _expressao_comando(self, no: ExpressaoComando) -> None:
        expr = no.expressao
        if isinstance(expr, (Se, Quando, Tente)):
            self._comando(expr)
            return
        if isinstance(expr, Chamada):
            info = getattr(expr, "info_chamada", None)
            if info is not None and info.nome_builtin == "error":
                args = self._args_codigo(info)
                self._linha(f"throw Kt.error({args});")
                return
            self._linha(self.expr_codigo(expr) + ";")
            return
        if isinstance(expr, Unario) and expr.operador in {"++", "--"}:
            self._linha(self.expr_codigo(expr) + ";")
            return
        # Expressões sem efeito colateral não precisam virar comando Java.
        if self._tem_efeito(expr):
            self._linha(self.expr_codigo(expr) + ";")

    def _tem_efeito(self, expr: No) -> bool:
        if isinstance(expr, (Chamada, Atribuicao, Unario, NaoNulo, Lance)):
            return True
        if isinstance(expr, Binario):
            return self._tem_efeito(expr.esquerda) or self._tem_efeito(expr.direita)
        if isinstance(expr, TextoInterpolado):
            return any(self._tem_efeito(p) for p in expr.partes if not hasattr(p, "texto"))
        return False

    def _atribuicao(self, no: Atribuicao) -> None:
        if isinstance(no.alvo, Indexacao):
            info = getattr(no.alvo, "info_indexacao", None)
            obj = self.expr_codigo(no.alvo.objeto)
            indice = self.expr_codigo(no.alvo.indice)
            if no.operador == "=":
                valor = self.expr_codigo(no.valor)
            else:
                atual = self._index_get(no.alvo)
                operador = no.operador[:-1]
                valor = f"({atual} {operador} {self.expr_codigo(no.valor)})"
            genero = info.genero if info else "desconhecida"
            if genero == "mapa":
                self._linha(f"{obj}.put({indice}, {valor});")
            elif genero == "lista":
                self._linha(f"{obj}.set({indice}, {valor});")
            elif genero == "array":
                self._linha(f"{obj}[{indice}] = {valor};")
            elif genero == "usuario":
                self._linha(f"{obj}.set({indice}, {valor});")
            else:
                self._linha(f"Kt.set({obj}, {indice}, {valor});")
            return
        if isinstance(no.alvo, Identificador) and no.alvo.nome in self.variaveis_capturadas:
            alvo = f"{nome_java(no.alvo.nome)}[0]"
        else:
            alvo = self.expr_codigo(no.alvo)
        valor = self.expr_codigo(no.valor)
        self._linha(f"{alvo} {no.operador} {valor};")

    def _se_comando(self, no: Se) -> None:
        self._linha(f"if ({self.expr_codigo(no.condicao)}) {{")
        self.nivel += 1
        self._comando(no.entao)
        self.nivel -= 1
        if no.senao is not None:
            self._linha("} else {")
            self.nivel += 1
            self._comando(no.senao)
            self.nivel -= 1
        self._linha("}")

    def _quando_comando(self, no: Quando) -> None:
        sujeito_codigo = None
        if no.sujeito is not None:
            sujeito_codigo = self.expr_codigo(no.sujeito)
            if not isinstance(no.sujeito, Identificador):
                temp = self._temporario("quando")
                self._linha(f"var {temp} = {sujeito_codigo};")
                sujeito_codigo = temp
        primeiro = True
        tem_else = False
        for entrada in no.entradas:
            if entrada.eh_else:
                tem_else = True
                if primeiro:
                    self._comando(entrada.corpo)
                else:
                    self._linha("} else {")
                    self.nivel += 1
                    self._comando(entrada.corpo)
                    self.nivel -= 1
                continue
            condicao = self._condicao_entrada(entrada, sujeito_codigo)
            if primeiro:
                self._linha(f"if ({condicao}) {{")
                primeiro = False
            else:
                self._linha(f"}} else if ({condicao}) {{")
            self.nivel += 1
            self._comando(entrada.corpo)
            self.nivel -= 1
        if not primeiro:
            self._linha("}")
        if tem_else:
            pass

    def _tente_comando(self, no: Tente) -> None:
        self._linha("try {")
        self.nivel += 1
        self._comando(no.corpo)
        self.nivel -= 1
        for captura in no.capturas:
            tipo = self._tipo_java(self._mapear_tipo_simples(captura.tipo))
            self._linha(f"}} catch ({tipo} {nome_java(captura.nome)}) {{")
            self.nivel += 1
            self._comando(captura.corpo)
            self.nivel -= 1
        if no.finalmente is not None:
            self._linha("} finally {")
            self.nivel += 1
            self._comando(no.finalmente)
            self.nivel -= 1
        self._linha("}")

    # ------------------------------------------------------------- laços
    def _para(self, no: Para) -> None:
        info: InfoLaco = getattr(no, "info_laco", InfoLaco("desconhecida"))
        if info.genero == "range":
            self._para_range(no, info)
            return
        if info.genero == "mapa":
            temp = self._temporario("mapa")
            self._linha(f"for (var {temp} : {self.expr_codigo(no.iteravel)}.entrySet()) {{")
            self.nivel += 1
            if len(no.nomes) >= 2:
                self._linha(f"{self._tipo_java(info.tipo_chave)} {nome_java(no.nomes[0])} = {temp}.getKey();")
                self._linha(f"{self._tipo_java(info.tipo_valor)} {nome_java(no.nomes[1])} = {temp}.getValue();")
            self._comando(no.corpo)
            self.nivel -= 1
            self._linha("}")
            return

        if isinstance(no.iteravel, Chamada):
            info_chamada = getattr(no.iteravel, "info_chamada", None)
            if info_chamada is not None and info_chamada.nome_builtin == "withIndex":
                receptor = self.expr_codigo(info_chamada.receptor) if info_chamada.receptor else ""
                temp = self._temporario("par")
                self._linha(f"for (var {temp} : Kt.withIndex({receptor})) {{")
                self.nivel += 1
                if len(no.nomes) >= 2:
                    self._linha(f"{self._tipo_java(info.tipo_chave)} {nome_java(no.nomes[0])} = {temp}.index;")
                    self._linha(f"{self._tipo_java(info.tipo_valor)} {nome_java(no.nomes[1])} = {temp}.value;")
                else:
                    self._linha(f"{self._tipo_java(info.tipo_elemento)} {nome_java(no.nomes[0])} = {temp}.value;")
                self._comando(no.corpo)
                self.nivel -= 1
                self._linha("}")
                return

        elemento = info.tipo_elemento
        tipo_iter = getattr(no.iteravel, "tipo", DESCONHECIDO)
        codigo_iter = self.expr_codigo(no.iteravel)
        if len(no.nomes) >= 2 and (elemento.nome in {"Pair", "Indexed"} or tipo_iter.nome in {"Pair", "Indexed"}):
            temp = self._temporario("par")
            self._linha(f"for (var {temp} : {codigo_iter}) {{")
            self.nivel += 1
            if elemento.nome == "Indexed" or tipo_iter.nome == "Indexed":
                self._linha(f"int {nome_java(no.nomes[0])} = {temp}.index;")
                self._linha(f"{self._tipo_java(info.tipo_valor)} {nome_java(no.nomes[1])} = {temp}.value;")
            else:
                self._linha(f"{self._tipo_java(info.tipo_chave)} {nome_java(no.nomes[0])} = {temp}.first;")
                self._linha(f"{self._tipo_java(info.tipo_valor)} {nome_java(no.nomes[1])} = {temp}.second;")
            self._comando(no.corpo)
            self.nivel -= 1
            self._linha("}")
            return

        tipo_java = self._tipo_java(elemento)
        if tipo_java == "void":
            tipo_java = "Object"
        self._linha(f"for ({tipo_java} {nome_java(no.nomes[0])} : {codigo_iter}) {{")
        self.nivel += 1
        self._comando(no.corpo)
        self.nivel -= 1
        self._linha("}")

    def _para_range(self, no: Para, info: InfoLaco) -> None:
        partes = self._partes_range(no.iteravel)
        if partes is None:
            self._linha(f"for (var {nome_java(no.nomes[0])} : {self.expr_codigo(no.iteravel)}) {{")
            self.nivel += 1
            self._comando(no.corpo)
            self.nivel -= 1
            self._linha("}")
            return
        inicio, fim, inclusivo, descendente, passo = partes
        tipo = info.tipo_elemento if not info.tipo_elemento.eh_desconhecido else T_INT
        tipo_java = "long" if tipo.nome == "Long" else ("char" if tipo.nome == "Char" else "int")
        var = nome_java(no.nomes[0])
        codigo_inicio = self._expr_convertido(inicio, tipo)
        codigo_fim = self._expr_convertido(fim, tipo)
        codigo_passo = self.expr_codigo(passo) if passo is not None else "1"

        fim_temp = None
        passo_temp = None
        if not self._simples(fim):
            fim_temp = self._temporario("fim")
            self._linha(f"{tipo_java} {fim_temp} = {codigo_fim};")
            codigo_fim = fim_temp
        if passo is not None and not self._simples(passo):
            passo_temp = self._temporario("passo")
            self._linha(f"{tipo_java} {passo_temp} = {codigo_passo};")
            codigo_passo = passo_temp

        if descendente:
            comparacao = ">=" if inclusivo else ">"
            incremento = f"{var} -= {codigo_passo}" if passo is not None else f"{var}--"
        else:
            comparacao = "<=" if inclusivo else "<"
            incremento = f"{var} += {codigo_passo}" if passo is not None else f"{var}++"
        self._linha(f"for ({tipo_java} {var} = {codigo_inicio}; {var} {comparacao} {codigo_fim}; {incremento}) {{")
        self.nivel += 1
        self._comando(no.corpo)
        self.nivel -= 1
        self._linha("}")

    def _partes_range(self, no: No) -> tuple[No, No, bool, bool, No | None] | None:
        passo = None
        descendente = False
        inclusivo = True
        base = no
        if isinstance(base, Infixo) and base.nome == "step":
            passo = base.direita
            base = base.esquerda
        if isinstance(base, Infixo) and base.nome == "downTo":
            descendente = True
            inclusivo = True
            return base.esquerda, base.direita, inclusivo, descendente, passo
        if isinstance(base, Infixo) and base.nome == "until":
            inclusivo = False
            return base.esquerda, base.direita, inclusivo, descendente, passo
        if isinstance(base, Binario) and base.operador in {"..", "..<"}:
            inclusivo = base.operador == ".."
            return base.esquerda, base.direita, inclusivo, descendente, passo
        return None

    def _simples(self, no: No) -> bool:
        # Apenas literais são repetidos com segurança; identificadores são
        # avaliados uma única vez em Kotlin, então usamos uma variável temporária.
        return isinstance(no, Literal)

    # --------------------------------------------------------- condições
    def _condicao_entrada(self, entrada: EntradaQuando, sujeito: str | None) -> str:
        partes = []
        for condicao in entrada.condicoes:
            partes.append(self._condicao_quando(condicao, sujeito))
        return " || ".join(f"({p})" for p in partes) or "true"

    def _condicao_quando(self, condicao: CondicaoQuando, sujeito: str | None) -> str:
        tipo = condicao.tipo
        if tipo == "valor":
            if sujeito is None:
                return self.expr_codigo(condicao.valor)
            return f"Kt.eq({sujeito}, {self.expr_codigo(condicao.valor)})"
        if tipo in {"em", "nao_em"}:
            valor = condicao.valor
            if sujeito is None:
                return self.expr_codigo(valor)
            texto = self._condicao_range(sujeito, valor)
            if tipo == "nao_em":
                texto = f"!({texto})"
            return texto
        if tipo in {"eh", "nao_eh"}:
            alvo = getattr(condicao, "tipo_mapeado", None)
            if alvo is None:
                alvo = self._mapear_tipo_simples(condicao.valor)
            tipo_java = self._tipo_instanceof(alvo)
            texto = f"(({sujeito}) instanceof {tipo_java})"
            if tipo == "nao_eh":
                texto = f"!({texto})"
            return texto
        return "true"

    def _condicao_range(self, sujeito: str, valor: No) -> str:
        if isinstance(valor, Binario) and valor.operador in {"..", "..<"}:
            a = self.expr_codigo(valor.esquerda)
            b = self.expr_codigo(valor.direita)
            if valor.operador == "..":
                return f"Kt.inRange({sujeito}, {a}, {b})"
            return f"Kt.inRangeExclusive({sujeito}, {a}, {b})"
        if isinstance(valor, Infixo) and valor.nome == "until":
            a = self.expr_codigo(valor.esquerda)
            b = self.expr_codigo(valor.direita)
            return f"Kt.inRangeExclusive({sujeito}, {a}, {b})"
        if isinstance(valor, Infixo) and valor.nome == "downTo":
            a = self.expr_codigo(valor.esquerda)
            b = self.expr_codigo(valor.direita)
            return f"Kt.inRangeDown({sujeito}, {a}, {b})"
        return f"Kt.contains({self.expr_codigo(valor)}, {sujeito})"

    # ----------------------------------------------------------- expressões
    def expr_codigo(self, no: No) -> str:
        if isinstance(no, Literal):
            return self._literal_codigo(no)
        if isinstance(no, TextoInterpolado):
            return self._texto_interpolado(no)
        if isinstance(no, Identificador):
            return self._identificador_codigo(no)
        if isinstance(no, Este):
            return "this"
        if isinstance(no, Super):
            return "super"
        if isinstance(no, Binario):
            return self._binario_codigo(no)
        if isinstance(no, Unario):
            return self._unario_codigo(no)
        if isinstance(no, Chamada):
            return self._chamada_codigo(no)
        if isinstance(no, AcessoMembro):
            return self._membro_codigo(no)
        if isinstance(no, Indexacao):
            return self._index_get(no)
        if isinstance(no, NaoNulo):
            return "Kt.notNull(" + self.expr_codigo(no.expressao) + ")"
        if isinstance(no, ConversaoAs):
            return self._conversao_as(no)
        if isinstance(no, Elvis):
            esq = self.expr_codigo(no.esquerda)
            dir_ = self.expr_codigo(no.direita)
            if isinstance(no.esquerda, (Identificador, Literal)):
                return f"({esq} != null ? {esq} : {dir_})"
            return f"Kt.elvis(() -> {esq}, () -> {dir_})"
        if isinstance(no, Lambda):
            return self._lambda_codigo(no)
        if isinstance(no, Se):
            return self._expr_se(no)
        if isinstance(no, Quando):
            return self._expr_quando(no)
        if isinstance(no, Tente):
            return self._expr_tente(no)
        if isinstance(no, ReferenciaClasse):
            if isinstance(no.expressao, Identificador):
                tipo = getattr(no.expressao, "tipo", None)
                if tipo is not None and tipo.nome == "ClasseRef":
                    return self._nome_qualificado_classe(no.expressao.nome) + ".class"
            return self.expr_codigo(no.expressao) + ".getClass()"
        if isinstance(no, Infixo):
            return self._infixo_codigo(no)
        raise self._erro(f"expressão não suportada na geração: {type(no).__name__}", no)

    def _literal_codigo(self, no: Literal) -> str:
        tipo = no.tipo_literal
        if tipo == "Int":
            return str(int(no.valor))
        if tipo == "Long":
            return str(int(no.valor)) + "L"
        if tipo == "Float":
            valor = float(no.valor)
            texto = repr(valor)
            if "e" not in texto and "E" not in texto and "." not in texto:
                texto += ".0"
            return texto + "f"
        if tipo == "Double":
            valor = float(no.valor)
            texto = repr(valor)
            if "e" not in texto and "E" not in texto and "." not in texto:
                texto += ".0"
            return texto
        if tipo == "Boolean":
            return "true" if no.valor else "false"
        if tipo == "Char":
            return self._char_literal(str(no.valor))
        if tipo == "String":
            return self._string_literal(str(no.valor))
        if tipo == "Null":
            return "null"
        return "null"

    def _string_literal(self, texto: str) -> str:
        partes = ['"']
        for c in texto:
            if c == "\\":
                partes.append("\\\\")
            elif c == '"':
                partes.append('\\"')
            elif c == "\n":
                partes.append("\\n")
            elif c == "\r":
                partes.append("\\r")
            elif c == "\t":
                partes.append("\\t")
            elif c == "\b":
                partes.append("\\b")
            elif c == "\f":
                partes.append("\\f")
            elif ord(c) < 32 or ord(c) == 127:
                partes.append(f"\\u{ord(c):04x}")
            else:
                partes.append(c)
        partes.append('"')
        return "".join(partes)

    def _char_literal(self, c: str) -> str:
        if not c:
            return "'\\u0000'"
        codigo = ord(c[0])
        especiais = {
            "\\": "\\\\",
            "'": "\\'",
            "\n": "\\n",
            "\r": "\\r",
            "\t": "\\t",
            "\b": "\\b",
            "\f": "\\f",
        }
        if c[0] in especiais:
            return "'" + especiais[c[0]] + "'"
        if codigo < 32 or codigo == 127:
            return f"'\\u{codigo:04x}'"
        return "'" + c[0] + "'"

    def _texto_interpolado(self, no: TextoInterpolado) -> str:
        pedacos: list[str] = []
        for parte in no.partes:
            if hasattr(parte, "texto"):
                pedacos.append(self._string_literal(parte.texto))
            else:
                pedacos.append("String.valueOf(" + self.expr_codigo(parte) + ")")
        if not pedacos:
            return '""'
        if len(pedacos) == 1:
            return pedacos[0]
        return "(" + " + ".join(pedacos) + ")"

    def _identificador_codigo(self, no: Identificador) -> str:
        nome = nome_java(no.nome)
        if no.nome in self.variaveis_capturadas:
            return f"{nome}[0]"
        simbolo = getattr(no, "info_simbolo", None)
        if simbolo is not None and isinstance(getattr(simbolo, "origem", None), InfoPropriedade):
            origem_prop = simbolo.origem
            if getattr(origem_prop, "eh_interface", False):
                return f"{self._nome_getter(no.nome)}()"
        if simbolo is not None:
            original = getattr(simbolo, "tipo_original", None) or simbolo.tipo
            novo = getattr(no, "tipo", original)
            if self._precisa_cast(original, novo):
                return self._cast_simples(nome, novo)
        return nome

    def _precisa_cast(self, origem: Tipo, alvo: Tipo) -> bool:
        if origem is None or alvo is None:
            return False
        if origem.eh_desconhecido or alvo.eh_desconhecido:
            return False
        if origem.sem_anulavel() == alvo.sem_anulavel():
            return False
        if origem.nome == alvo.nome:
            return False
        if origem.nome in {"Any", "Null"}:
            return True
        if alvo.eh_primitivo:
            return origem.nome != alvo.nome or origem.anulavel != alvo.anulavel
        if alvo.eh_texto:
            return origem.nome not in {"String", "Any"} or origem.nome == "Any"
        if alvo.eh_classe_usuario or alvo.eh_lista or alvo.eh_mapa or alvo.eh_array or alvo.nome in {"Set", "MutableSet"}:
            return True
        return False

    def _cast_simples(self, codigo: str, alvo: Tipo) -> str:
        if alvo.eh_primitivo:
            return f"(({self._tipo_java(alvo, boxed=True)}) {codigo})"
        if alvo.nome in {"Any", "Desconhecido", "Null", "Nothing"}:
            return codigo
        return f"(({self._tipo_java(alvo)}) {codigo})"

    def _expr_convertido(self, no: No, alvo: Tipo) -> str:
        codigo = self.expr_codigo(no)
        origem = getattr(no, "tipo", None) or DESCONHECIDO
        if self._precisa_cast(origem, alvo):
            return self._cast_simples(codigo, alvo)
        return codigo

    def _binario_codigo(self, no: Binario) -> str:
        op = no.operador
        info = getattr(no, "info_binario", None)
        esq = self.expr_codigo(no.esquerda)
        if op in {"is", "!is"}:
            alvo = getattr(no, "tipo_direita", None)
            if alvo is None:
                alvo = DESCONHECIDO
            tipo_java = self._tipo_instanceof(alvo)
            texto = f"({esq} instanceof {tipo_java})"
            return f"!({texto})" if op == "!is" else texto
        if op in {"in", "!in"}:
            dir_ = self.expr_codigo(no.direita)
            tipo_dir = getattr(no.direita, "tipo", DESCONHECIDO)
            if info is not None and info.metodo == "contains" and tipo_dir.eh_classe_usuario:
                texto = f"{dir_}.contains({esq})"
            else:
                texto = f"Kt.contains({dir_}, {esq})"
            return f"!({texto})" if op == "!in" else texto
        if op in {"..", "..<"}:
            dir_ = self.expr_codigo(no.direita)
            return f"Kt.range({esq}, {dir_}, {str(op == '..').lower()})"
        if op in {"&&", "||"}:
            dir_ = self.expr_codigo(no.direita)
            return f"({esq} {op} {dir_})"
        if op in {"===", "!=="}:
            dir_ = self.expr_codigo(no.direita)
            return f"({esq} {'==' if op == '===' else '!='} {dir_})"
        if op in {"==", "!="}:
            dir_ = self.expr_codigo(no.direita)
            tipo_esq = getattr(no.esquerda, "tipo", DESCONHECIDO)
            tipo_dir = getattr(no.direita, "tipo", DESCONHECIDO)
            primitivo = (
                tipo_esq.eh_primitivo and tipo_dir.eh_primitivo
                and not tipo_esq.anulavel and not tipo_dir.anulavel
            )
            if primitivo:
                return f"({esq} {op} {dir_})"
            if op == "==":
                return f"Kt.eq({esq}, {dir_})"
            return f"!Kt.eq({esq}, {dir_})"
        if op == "+" and info is not None and info.genero == "texto":
            dir_ = self.expr_codigo(no.direita)
            return f"({esq} + {dir_})"
        if op in {"<", ">", "<=", ">="}:
            dir_ = self.expr_codigo(no.direita)
            tipo_esq = getattr(no.esquerda, "tipo", DESCONHECIDO)
            tipo_dir = getattr(no.direita, "tipo", DESCONHECIDO)
            if info is not None and info.genero == "comparacao" and info.metodo == "compareTo":
                return f"({esq}.compareTo({dir_}) {op} 0)"
            if (
                tipo_esq.eh_primitivo and tipo_dir.eh_primitivo
                and not tipo_esq.anulavel and not tipo_dir.anulavel
            ):
                return f"({esq} {op} {dir_})"
            return f"(Kt.compare({esq}, {dir_}) {op} 0)"
        dir_ = self.expr_codigo(no.direita)
        if info is not None and info.genero == "operador" and info.metodo:
            return f"({esq}.{info.metodo}({dir_}))"
        return f"({esq} {op} {dir_})"

    def _unario_codigo(self, no: Unario) -> str:
        operando = self.expr_codigo(no.operando)
        info = getattr(no, "info_binario", None)
        if info is not None and info.metodo == "unaryMinus":
            return f"{operando}.unaryMinus()"
        if no.operador in {"++", "--"}:
            return f"{no.operador}{operando}" if no.prefixo else f"{operando}{no.operador}"
        if no.prefixo:
            return f"({no.operador}{operando})"
        return f"({operando}{no.operador})"

    def _conversao_as(self, no: ConversaoAs) -> str:
        alvo = self._mapear_tipo_simples(no.tipo)
        codigo = self.expr_codigo(no.expressao)
        origem = getattr(no.expressao, "tipo", DESCONHECIDO)
        if no.seguro:
            tipo_java = self._tipo_java(alvo, boxed=alvo.eh_primitivo)
            return f"({codigo} instanceof {tipo_java} ? ({tipo_java}) {codigo} : null)"
        if alvo.eh_primitivo and origem.nome in {"Long", "Double", "Float"} and origem.nome != alvo.nome:
            metodo = {"Int": "intValue", "Long": "longValue", "Double": "doubleValue", "Float": "floatValue"}[alvo.nome]
            return f"((Number) {codigo}).{metodo}()"
        return self._cast_simples(codigo, alvo)

    def _infixo_codigo(self, no: Infixo) -> str:
        esq = self.expr_codigo(no.esquerda)
        dir_ = self.expr_codigo(no.direita)
        if no.nome == "to":
            return f"Kt.to({esq}, {dir_})"
        if no.nome == "until":
            return f"Kt.range({esq}, {dir_}, false)"
        if no.nome == "downTo":
            return f"Kt.rangeDown({esq}, {dir_})"
        if no.nome == "step":
            return f"Kt.rangeStep({esq}, {dir_})"
        return f"Kt.infix({self._string_literal(no.nome)}, {esq}, {dir_})"

    def _index_get(self, no: Indexacao) -> str:
        info = getattr(no, "info_indexacao", None)
        obj = self.expr_codigo(no.objeto)
        indice = self.expr_codigo(no.indice)
        genero = info.genero if info else "desconhecida"
        if genero == "mapa":
            return f"{obj}.get({indice})"
        if genero == "lista":
            return f"{obj}.get({indice})"
        if genero == "array":
            tipo = getattr(no.objeto, "tipo", DESCONHECIDO)
            if tipo.eh_array:
                return f"{obj}[{indice}]"
            return f"Kt.get({obj}, {indice})"
        if genero == "texto":
            return f"{obj}.charAt({indice})"
        if genero == "usuario":
            return f"{obj}.get({indice})"
        return f"Kt.get({obj}, {indice})"

    # --------------------------------------------------------------- chamadas
    def _args_codigo(self, info: InfoChamada | None, expr: Chamada | None = None) -> str:
        argumentos = None
        if info is not None and info.argumentos_ordenados is not None:
            argumentos = info.argumentos_ordenados
        elif expr is not None:
            argumentos = expr.argumentos
        if not argumentos:
            return ""
        return ", ".join(self.expr_codigo(a.valor) for a in argumentos)

    def _chamada_codigo(self, no: Chamada) -> str:
        info = getattr(no, "info_chamada", None)
        if info is None:
            return self.expr_codigo(no.funcao) + "(" + self._args_codigo(None, no) + ")"
        args = self._args_codigo(info, no)
        genero = info.genero

        if genero == "topo":
            return f"{nome_java(info.nome)}({args})"
        if genero == "construtor":
            tipo = self._tipo_java(info.retorno)
            if tipo == "void":
                tipo = info.nome
            return f"new {tipo}({args})"
        if genero == "metodo":
            if info.receptor is None:
                return f"{nome_java(info.nome)}({args})"
            recv = self.expr_codigo(info.receptor)
            acesso = f"{recv}.{nome_java(info.nome)}({args})"
            if info.eh_seguro:
                return f"({recv} == null ? null : {acesso})"
            return acesso
        if genero == "estatica":
            if info.nome == "Thread.sleep":
                return f"Kt.sleep({args})"
            if "." in info.nome:
                return f"{info.nome}({args})"
            recv = self.expr_codigo(info.receptor) if info.receptor is not None else ""
            return f"{recv}.{nome_java(info.nome)}({args})"
        if genero == "funcao_valor":
            callee = self.expr_codigo(no.funcao)
            tipo = getattr(no.funcao, "tipo", None)
            if tipo is not None and tipo.eh_funcao:
                retorno = tipo.retorno_funcao()
                n_params = len(tipo.parametros_funcao())
                if n_params == 0 and retorno.eh_unidade:
                    return callee + ".run()"
                if n_params == 0:
                    return callee + ".apply()"
                if retorno.eh_unidade:
                    return callee + ".accept(" + args + ")"
                if retorno.nome == "Boolean" and n_params == 1:
                    return callee + ".test(" + args + ")"
                return callee + ".apply(" + args + ")"
            return callee + ".apply(" + args + ")"
        if genero == "builtin":
            return self._builtin_codigo(no, info, args)
        if genero == "desconhecida":
            return self.expr_codigo(no.funcao) + "(" + args + ")"
        return self.expr_codigo(no.funcao) + "(" + args + ")"

    def _tipo_args_explicitos(self, tipo: Tipo | None) -> str:
        if tipo is None or self._tipo_tem_generico(tipo):
            return ""
        if tipo.eh_lista or tipo.nome in {"Set", "MutableSet"} or tipo.eh_array:
            elemento = tipo.elemento()
            if elemento.eh_desconhecido:
                return ""
            return "<" + self._tipo_java(elemento, boxed=True) + ">"
        if tipo.eh_mapa:
            chave = tipo.chave()
            valor = tipo.valor()
            if chave.eh_desconhecido and valor.eh_desconhecido:
                return ""
            return "<" + self._tipo_java(chave, boxed=True) + ", " + self._tipo_java(valor, boxed=True) + ">"
        return ""

    def _builtin_codigo(self, no: Chamada, info: InfoChamada, args: str) -> str:
        nome = info.nome_builtin or info.nome
        recv = self.expr_codigo(info.receptor) if info.receptor is not None else None
        tipo_rec = info.tipo_receptor or DESCONHECIDO
        if recv is not None and tipo_rec.eh_range:
            recv = f"Kt.toList({recv})"
            tipo_rec = tipo_lista(tipo_rec.elemento())

        if recv is None:
            # funções de topo
            if nome == "println":
                return f"System.out.println({args})" if args else "System.out.println()"
            if nome == "print":
                return f"System.out.print({args})"
            if nome in {"readLine", "readln"}:
                return "Kt.readLine()"
            if nome == "readInt":
                return "Kt.readInt()"
            if nome == "readLong":
                return "Kt.readLong()"
            if nome == "readDouble":
                return "Kt.readDouble()"
            if nome in {"listOf", "mutableListOf", "arrayListOf", "setOf", "mutableSetOf", "hashSetOf"}:
                tipo_args = self._tipo_args_explicitos(info.retorno)
                return f"Kt.{tipo_args}{nome}({args})" if tipo_args else f"Kt.{nome}({args})"
            if nome in {"mapOf", "mutableMapOf", "linkedMapOf"}:
                tipo_args = self._tipo_args_explicitos(info.retorno)
                return f"Kt.{tipo_args}{nome}({args})" if tipo_args else f"Kt.{nome}({args})"
            if nome == "arrayOf":
                tipo_args = self._tipo_args_explicitos(info.retorno)
                return f"Kt.{tipo_args}arrayOf({args})" if tipo_args else f"Kt.arrayOf({args})"
            if nome in {"intArrayOf", "longArrayOf", "doubleArrayOf", "charArrayOf", "booleanArrayOf"}:
                return f"Kt.{nome}({args})"
            if nome == "emptyList":
                tipo_args = self._tipo_args_explicitos(info.retorno)
                return f"Kt.{tipo_args}emptyList()" if tipo_args else "Kt.emptyList()"
            if nome == "emptySet":
                tipo_args = self._tipo_args_explicitos(info.retorno)
                return f"Kt.{tipo_args}emptySet()" if tipo_args else "Kt.emptySet()"
            if nome == "emptyMap":
                tipo_args = self._tipo_args_explicitos(info.retorno)
                return f"Kt.{tipo_args}emptyMap()" if tipo_args else "Kt.emptyMap()"
            if nome == "Regex":
                return f"Kt.regex({args})"
            if nome == "Pair":
                return f"Kt.to({args})"
            if nome == "Triple":
                return f"Kt.triple({args})"
            if nome == "require":
                return f"Kt.require({args})"
            if nome == "check":
                return f"Kt.check({args})"
            if nome == "error":
                return f"Kt.error({args})"
            if nome in {"maxOf", "minOf"}:
                return f"Kt.{nome}({args})"
            if nome == "abs":
                return f"Math.abs({args})"
            if nome == "sqrt":
                return f"Math.sqrt({args})"
            if nome == "pow":
                return f"Math.pow({args})"
            if nome == "String":
                return f"new String({args})"
            if nome == "thread":
                return f"Kt.thread({args})"
            if nome == "repeatTop":
                return f"Kt.repeatTimes({args})"
            return f"Kt.{nome}({args})"

        # métodos
        if nome == "join" and tipo_rec.nome == "Thread":
            return f"Kt.join({recv})"
        if tipo_rec.nome in {"LinkedBlockingQueue", "ArrayBlockingQueue", "BlockingQueue"}:
            if nome == "put":
                return f"Kt.putQueue({recv}, {args})"
            if nome == "take":
                return f"Kt.takeQueue({recv})"
            if nome == "poll":
                return f"Kt.pollQueue({recv}{', ' + args if args else ''})"
            if nome == "offer":
                return f"Kt.offerQueue({recv}{', ' + args if args else ''})"
        if nome == "await" and tipo_rec.nome == "CountDownLatch":
            return f"Kt.awaitLatch({recv})"
        if nome in {"readLine", "close", "ready"} and tipo_rec.nome == "BufferedReader":
            mapa_buf = {
                "readLine": "bufferedReadLine",
                "close": "closeQuietly",
                "ready": "bufferedReady",
            }
            return f"Kt.{mapa_buf[nome]}({recv})"
        if nome == "withLock":
            if info.retorno is not None and info.retorno.eh_unidade:
                return f"Kt.withLock({recv}{', ' + args if args else ''})"
            return f"Kt.withLockValue({recv}{', ' + args if args else ''})"
        if nome == "use":
            if info.retorno is not None and info.retorno.eh_unidade:
                return f"Kt.use({recv}{', ' + args if args else ''})"
            return f"Kt.useValue({recv}{', ' + args if args else ''})"
        if nome == "repeatInt":
            return f"Kt.repeatTimes({recv}, {args})"
        if nome in {"uppercase", "lowercase", "trim", "trimEnd", "trimStart", "trimIndent"}:
            return f"Kt.{nome}({recv})"
        if nome in {"repeat", "padStart", "padEnd"}:
            return f"Kt.{nome}({recv}{', ' + args if args else ''})"
        if nome == "format":
            return f"String.format({recv}{', ' + args if args else ''})"
        if nome == "matches":
            return f"Kt.matches({recv}{', ' + args if args else ''})"
        if nome in {"toIntOrNull", "toDoubleOrNull", "toLongOrNull", "toBoolean"}:
            return f"Kt.{nome}({recv})"
        if nome in {"toInt", "toLong", "toDouble", "toFloat", "toStringRadix"}:
            if nome == "toStringRadix":
                return f"Kt.toStringRadix({recv}{', ' + args if args else ''})"
            return f"Kt.{nome}({recv})"
        if nome == "toCharArray":
            return f"{recv}.toCharArray()"
        if nome == "split":
            return f"Kt.split({recv}{', ' + args if args else ''})"
        if nome == "lines":
            return f"Kt.lines({recv})"
        if nome == "length":
            return f"Kt.length({recv})"
        if nome == "size":
            if tipo_rec.eh_array:
                return f"{recv}.length"
            if tipo_rec.eh_mapa or tipo_rec.eh_lista or tipo_rec.nome in {"Set", "MutableSet"}:
                return f"{recv}.size()"
            return f"Kt.size({recv})"
        if nome == "size_array":
            return f"{recv}.length"
        if nome in {"first", "last", "single", "random"}:
            return f"Kt.{nome}({recv})"
        if nome in {"firstOrNull", "lastOrNull", "find", "findLast", "singleOrNull"}:
            return f"Kt.{nome}({recv}{', ' + args if args else ''})"
        if nome == "indices":
            return f"Kt.indices({recv})"
        if nome == "lastIndex":
            return f"Kt.lastIndex({recv})"
        if nome in {"get", "elementAt", "getOrNull"}:
            if tipo_rec.eh_texto and nome == "get":
                return f"{recv}.charAt({args})"
            if tipo_rec.eh_mapa:
                return f"{recv}.get({args})" if nome != "getOrNull" else f"Kt.getOrNull({recv}, {args})"
            if tipo_rec.eh_lista:
                return f"{recv}.get({args})" if nome != "getOrNull" else f"Kt.getOrNull({recv}, {args})"
            if tipo_rec.eh_array:
                return f"Kt.get({recv}, {args})"
            if nome == "get":
                return f"{recv}.get({args})"
            return f"Kt.getOrNull({recv}, {args})"
        if nome == "set":
            if tipo_rec.eh_mapa:
                return f"{recv}.put({args})"
            if tipo_rec.eh_lista:
                return f"{recv}.set({args})"
            if tipo_rec.eh_array:
                return f"Kt.set({recv}, {args})"
            return f"{recv}.set({args})"
        if nome == "contains":
            if tipo_rec.eh_array:
                return f"Kt.contains({recv}, {args})"
            return f"{recv}.contains({args})"
        if nome in {"isEmpty", "isNotEmpty"}:
            if tipo_rec.eh_mapa or tipo_rec.eh_lista or tipo_rec.nome in {"Set", "MutableSet"}:
                return f"{recv}.{nome}()"
            return f"Kt.{nome}({recv})"
        if nome in {"isBlank", "isNotBlank"}:
            return f"Kt.{nome}({recv})"
        if nome in {"add", "addAll", "clear", "sort", "reverse"}:
            return f"{recv}.{nome}({args})" if args else f"{recv}.{nome}()"
        if nome in {"remove", "removeAt"}:
            return f"Kt.{nome}({recv}, {args})"
        if nome in {"addAll"}:
            return f"{recv}.addAll({args})"
        if nome == "put":
            return f"{recv}.put({args})"
        if nome == "getOrDefault":
            return f"{recv}.getOrDefault({args})"
        if nome == "keys":
            return f"{recv}.keySet()"
        if nome == "values":
            return f"{recv}.values()"
        if nome == "entries":
            return f"{recv}.entrySet()"
        if nome in {"containsKey", "containsValue"}:
            return f"{recv}.{nome}({args})"
        if nome in {"toList", "toMutableList", "toSet", "toMutableMap"}:
            return f"Kt.{nome}({recv})"
        if nome in {"sorted", "sortedDescending", "reversed", "distinct", "shuffled"}:
            return f"Kt.{nome}({recv})"
        if nome in {"take", "drop"}:
            return f"Kt.{nome}({recv}, {args})"
        if nome == "joinToString":
            return f"Kt.joinToString({recv}{', ' + args if args else ''})"
        if nome in {"sum", "average", "minOrNull", "maxOrNull"}:
            return f"Kt.{nome}({recv})"
        if nome in {"map", "mapNotNull", "mapIndexed", "flatMap", "filter", "filterNot", "filterNotNull"}:
            return f"Kt.{nome}({recv}{', ' + args if args else ''})"
        if nome == "forEach" and tipo_rec.eh_mapa:
            return f"Kt.forEachMap({recv}{', ' + args if args else ''})"
        if nome in {"forEach", "forEachIndexed", "fold", "reduce", "any", "all", "none", "count"}:
            return f"Kt.{nome}({recv}{', ' + args if args else ''})"
        if nome in {"sortedBy", "sortedByDescending", "groupBy", "associateBy", "associateWith"}:
            return f"Kt.{nome}({recv}{', ' + args if args else ''})"
        if nome == "withIndex":
            return f"Kt.withIndex({recv})"
        if nome == "sumOf":
            return f"Kt.sumOf({recv}, {args})"
        if nome == "mapValues":
            return f"Kt.mapValues({recv}, {args})"
        if nome == "mapKeys":
            return f"Kt.mapKeys({recv}, {args})"
        if nome == "toString":
            if args:
                return f"Kt.toStringRadix({recv}, {args})"
            return f"{recv}.toString()"
        if nome == "equals":
            return f"{recv}.equals({args})"
        if nome == "hashCode":
            return f"{recv}.hashCode()"
        if nome == "compareTo":
            return f"Kt.compare({recv}, {args})"
        if nome == "code":
            return f"((int) {recv})"
        if nome == "digitToInt":
            return f"Character.digit({recv}, 10)"
        if nome in {"isDigit", "isLetter", "isWhitespace", "isUpperCase", "isLowerCase"}:
            metodo = {"isDigit": "isDigit", "isLetter": "isLetter", "isWhitespace": "isWhitespace",
                      "isUpperCase": "isUpperCase", "isLowerCase": "isLowerCase"}[nome]
            return f"Character.{metodo}({recv})"
        if nome in {"uppercaseChar", "lowercaseChar"}:
            return f"Kt.{nome}({recv})"
        if nome in {"coerceAtLeast", "coerceAtMost"}:
            return f"Kt.{nome}({recv}, {args})"
        if nome == "absoluteValue":
            return f"Math.abs({recv})"
        if nome in {"inc", "dec"}:
            return f"({recv} {'+' if nome == 'inc' else '-'} 1)"
        if nome == "rangeTo":
            return f"Kt.range({recv}, {args}, true)"
        if nome in {"plusChar", "minusChar"}:
            return f"Kt.{nome}({recv}, {args})"
        # fallback para métodos que existem em Java
        return f"{recv}.{nome_java(nome)}({args})"

    # --------------------------------------------------------------- membros
    def _membro_codigo(self, no: AcessoMembro) -> str:
        info = getattr(no, "info_membro", None)
        obj = self.expr_codigo(no.objeto)
        nome = nome_java(no.nome)
        genero = info.genero if info else "desconhecida"
        nome_builtin = info.nome_builtin if info else None

        if genero == "propriedade":
            acesso = f"{obj}.{nome}"
        elif genero == "getter":
            acesso = f"{obj}.{self._nome_getter(no.nome)}()"
        elif genero == "estatica":
            acesso = f"{obj}.{nome}"
        elif genero == "enum":
            acesso = f"{obj}.{nome}"
        elif genero == "enum_prop":
            acesso = f"{obj}.{'name()' if no.nome == 'name' else 'ordinal()'}"
        elif genero == "metodo":
            acesso = f"{obj}::{nome}"
        elif genero == "classe":
            acesso = obj
        elif genero == "pair_prop":
            acesso = f"{obj}.{no.nome}"
        elif genero == "entry_prop":
            acesso = f"{obj}.{'getKey()' if no.nome == 'key' else 'getValue()'}"
        elif genero == "builtin":
            if nome_builtin == "length":
                tipo_obj = getattr(no.objeto, "tipo", DESCONHECIDO)
                acesso = f"{obj}.length()" if tipo_obj.eh_texto else f"Kt.length({obj})"
            elif nome_builtin in {"size"}:
                tipo_obj = getattr(no.objeto, "tipo", DESCONHECIDO)
                if tipo_obj.eh_array:
                    acesso = f"{obj}.length"
                elif tipo_obj.eh_lista or tipo_obj.eh_mapa or tipo_obj.nome in {"Set", "MutableSet"}:
                    acesso = f"{obj}.size()"
                else:
                    acesso = f"Kt.size({obj})"
            elif nome_builtin == "size_array":
                acesso = f"{obj}.length"
            elif nome_builtin in {"first", "last"}:
                acesso = f"Kt.{nome_builtin}({obj})"
            elif nome_builtin == "indices":
                acesso = f"Kt.indices({obj})"
            elif nome_builtin == "lastIndex":
                acesso = f"Kt.lastIndex({obj})"
            elif nome_builtin == "keys":
                acesso = f"{obj}.keySet()"
            elif nome_builtin == "values":
                acesso = f"{obj}.values()"
            elif nome_builtin == "entries":
                acesso = f"{obj}.entrySet()"
            elif nome_builtin == "simpleName":
                acesso = f"{obj}.getSimpleName()"
            elif nome_builtin == "className":
                acesso = f"{obj}.getName()"
            elif nome_builtin == "indexed_index":
                acesso = f"{obj}.index"
            elif nome_builtin == "indexed_value":
                acesso = f"{obj}.value"
            elif nome_builtin == "message":
                acesso = f"{obj}.getMessage()"
            elif nome_builtin == "cause":
                acesso = f"{obj}.getCause()"
            else:
                acesso = f"{obj}.{nome}"
        else:
            if no.nome in {"size", "length"}:
                acesso = f"Kt.size({obj})"
            else:
                acesso = f"{obj}.{nome}"

        if no.seguro:
            return f"({obj} == null ? null : {acesso})"
        return acesso

    # --------------------------------------------------------- lambda / IIFE
    def _lambda_codigo(self, no: Lambda) -> str:
        tipos = getattr(no, "tipos_parametros", None)
        parametros: list[str] = []
        if no.parametros:
            for i, p in enumerate(no.parametros):
                tipo = None
                if tipos and i < len(tipos):
                    tipo = tipos[i]
                elif p.tipo is not None:
                    tipo = self._mapear_tipo_simples(p.tipo)
                if tipo is not None and not tipo.eh_desconhecido and not self._tipo_tem_generico(tipo):
                    parametros.append(f"{self._tipo_java(tipo, boxed=tipo.eh_primitivo)} {nome_java(p.nome)}")
                else:
                    parametros.append(nome_java(p.nome))
        elif getattr(no, "parametro_implicito", None) is not None:
            parametros.append("it")
        else:
            parametros.append("")

        # Parâmetros tipados exigem parênteses em Java; usamos parênteses
        # sempre, o que também é válido para lambdas de um parâmetro.
        params_txt = "(" + ", ".join(parametros) + ")"

        tipo_funcao = getattr(no, "tipo", None)
        retorno = T_UNIT
        if tipo_funcao is not None and tipo_funcao.eh_funcao:
            retorno = tipo_funcao.retorno_funcao()
        elif getattr(no, "tipo_corpo", None) is not None:
            retorno = no.tipo_corpo

        comandos = no.corpo.comandos
        if len(comandos) == 1 and isinstance(comandos[0], ExpressaoComando):
            return f"{params_txt} -> {self.expr_codigo(comandos[0].expressao)}"

        texto = self._capturar(lambda: self._comando_com_retorno(no.corpo, retorno))
        base = "    " * self.nivel
        corpo_ind = "\n".join(
            (base + "    " + linha if linha.strip() else "") for linha in texto.splitlines()
        )
        return f"{params_txt} -> {{\n{corpo_ind}\n{base}}}"

    def _percorrer_ast(self, no: No):
        yield no
        if dataclasses.is_dataclass(no):
            for campo in dataclasses.fields(no):
                valor = getattr(no, campo.name, None)
                if isinstance(valor, No):
                    yield from self._percorrer_ast(valor)
                elif isinstance(valor, list):
                    for item in valor:
                        if isinstance(item, No):
                            yield from self._percorrer_ast(item)

    def _nomes_atribuidos(self, raiz: No) -> set[str]:
        nomes: set[str] = set()
        for no in self._percorrer_ast(raiz):
            if isinstance(no, Atribuicao) and isinstance(no.alvo, Identificador):
                nomes.add(no.alvo.nome)
            elif isinstance(no, Unario) and no.operador in {"++", "--"} and isinstance(no.operando, Identificador):
                nomes.add(no.operando.nome)
        return nomes

    def _nomes_declarados(self, raiz: No) -> set[str]:
        nomes: set[str] = set()
        for no in self._percorrer_ast(raiz):
            if isinstance(no, DeclaracaoVariavel):
                nomes.add(no.nome)
            elif isinstance(no, DeclaracaoDesestruturacao):
                nomes.update(no.nomes)
        return nomes

    def _calcular_variaveis_capturadas(self, raiz: No | None) -> set[str]:
        if raiz is None:
            return set()
        declarados = self._nomes_declarados(raiz)
        atribuidos_em_lambda: set[str] = set()
        for no in self._percorrer_ast(raiz):
            if isinstance(no, Lambda):
                atribuidos_em_lambda |= self._nomes_atribuidos(no.corpo)
        return declarados & atribuidos_em_lambda

    def _capturar(self, funcao) -> str:
        linhas = self.linhas
        nivel = self.nivel
        self.linhas = []
        self.nivel = 0
        try:
            funcao()
            return "\n".join(self.linhas)
        finally:
            self.linhas = linhas
            self.nivel = nivel

    def _iife(self, texto: str, tipo: Tipo) -> str:
        tipo_box = self._tipo_java(tipo, boxed=True) if tipo is not None else "Object"
        if tipo_box in {"void", "Void"}:
            tipo_box = "Object"
        base = "    " * self.nivel
        corpo_ind = "\n".join(
            (base + "    " + linha if linha.strip() else "") for linha in texto.splitlines()
        )
        return (
            f"((java.util.function.Supplier<{tipo_box}>) (() -> {{\n"
            f"{corpo_ind}\n"
            f"{base}}})).get()"
        )

    def _termina_fluxo(self, no: No) -> bool:
        if isinstance(no, (Retorne, Lance, Quebre, Continue)):
            return True
        tipo = getattr(no, "tipo", None)
        return tipo is not None and tipo.eh_nada

    def _comando_com_retorno(self, no: No, tipo: Tipo) -> None:
        retorna = tipo is not None and not tipo.eh_unidade
        if isinstance(no, Bloco):
            comandos = no.comandos
            if not comandos:
                if retorna:
                    self._linha("return null;")
                return
            for comando in comandos[:-1]:
                self._comando(comando)
            ultimo = comandos[-1]
            if isinstance(ultimo, ExpressaoComando):
                if retorna:
                    self._linha("return " + self.expr_codigo(ultimo.expressao) + ";")
                else:
                    self._comando(ultimo)
                return
            if isinstance(ultimo, (Se, Quando, Tente)):
                if retorna:
                    self._linha("return " + self.expr_codigo(ultimo) + ";")
                else:
                    self._comando(ultimo)
                return
            self._comando(ultimo)
            if retorna and not self._termina_fluxo(ultimo):
                self._linha("return null;")
            return

        if self._termina_fluxo(no):
            self._comando(no)
            return

        if isinstance(no, ExpressaoComando):
            if retorna:
                self._linha("return " + self.expr_codigo(no.expressao) + ";")
            else:
                self._comando(no)
            return
        if isinstance(no, (Se, Quando, Tente)):
            if retorna:
                self._linha("return " + self.expr_codigo(no) + ";")
            else:
                self._comando(no)
            return
        self._comando(no)
        if retorna and not self._termina_fluxo(no):
            self._linha("return null;")

    # ------------------------------------------------------- if/when/try expr
    def _expr_simples(self, no: No) -> str | None:
        if isinstance(no, ExpressaoComando):
            return self.expr_codigo(no.expressao)
        if isinstance(no, Bloco):
            if len(no.comandos) == 1:
                unico = no.comandos[0]
                if isinstance(unico, ExpressaoComando):
                    return self.expr_codigo(unico.expressao)
                if isinstance(unico, (Se, Quando, Tente)) and not getattr(unico, "tipo", T_UNIT).eh_unidade:
                    return self.expr_codigo(unico)
            return None
        if isinstance(no, Se) and no.senao is not None:
            a = self._expr_simples(no.entao)
            b = self._expr_simples(no.senao)
            if a is not None and b is not None:
                return f"({self.expr_codigo(no.condicao)} ? {a} : {b})"
            return None
        if isinstance(no, Quando):
            return self._expr_quando(no)
        if isinstance(no, Tente):
            return self._expr_tente(no)
        return None

    def _expr_se(self, no: Se) -> str:
        condicao = self.expr_codigo(no.condicao)
        a = self._expr_simples(no.entao)
        b = self._expr_simples(no.senao) if no.senao is not None else None
        if a is not None and b is not None:
            return f"({condicao} ? {a} : {b})"

        tipo = getattr(no, "tipo", DESCONHECIDO)
        if tipo.eh_unidade:
            tipo = T_ANY

        def corpo() -> None:
            self._linha(f"if ({condicao}) {{")
            self.nivel += 1
            self._comando_com_retorno(no.entao, tipo)
            self.nivel -= 1
            if no.senao is not None:
                self._linha("} else {")
                self.nivel += 1
                self._comando_com_retorno(no.senao, tipo)
                self.nivel -= 1
            self._linha("}")
            if no.senao is None:
                self._linha("return null;")

        texto = self._capturar(corpo)
        return self._iife(texto, tipo)

    def _expr_quando(self, no: Quando) -> str:
        tipo = getattr(no, "tipo", DESCONHECIDO)
        if tipo.eh_unidade:
            tipo = T_ANY
        sujeito_codigo = None
        sujeito_simples = no.sujeito is None or isinstance(no.sujeito, Identificador)
        if no.sujeito is not None:
            sujeito_codigo = self.expr_codigo(no.sujeito)

        entradas_com_else = [e for e in no.entradas if e.eh_else]
        entradas_normais = [e for e in no.entradas if not e.eh_else]
        tem_else = bool(entradas_com_else)

        if sujeito_simples and tem_else:
            else_expr = self._expr_simples(entradas_com_else[-1].corpo)
            simples = [self._expr_simples(e.corpo) for e in entradas_normais]
            if else_expr is not None and all(s is not None for s in simples):
                resultado = else_expr
                for entrada, expr_simples in zip(reversed(entradas_normais), reversed(simples)):
                    condicao = self._condicao_entrada(entrada, sujeito_codigo)
                    resultado = f"({condicao} ? {expr_simples} : {resultado})"
                return resultado

        def corpo() -> None:
            sujeito_local = sujeito_codigo
            if no.sujeito is not None and not sujeito_simples:
                sujeito_local = self._temporario("quando")
                self._linha(f"var {sujeito_local} = {sujeito_codigo};")
            primeiro = True
            for entrada in no.entradas:
                if entrada.eh_else:
                    if primeiro:
                        self._comando_com_retorno(entrada.corpo, tipo)
                    else:
                        self._linha("} else {")
                        self.nivel += 1
                        self._comando_com_retorno(entrada.corpo, tipo)
                        self.nivel -= 1
                    continue
                condicao = self._condicao_entrada(entrada, sujeito_local)
                if primeiro:
                    self._linha(f"if ({condicao}) {{")
                    primeiro = False
                else:
                    self._linha(f"}} else if ({condicao}) {{")
                self.nivel += 1
                self._comando_com_retorno(entrada.corpo, tipo)
                self.nivel -= 1
            if not primeiro:
                self._linha("}")
            if not tem_else:
                self._linha("return null;")

        texto = self._capturar(corpo)
        return self._iife(texto, tipo)

    def _expr_tente(self, no: Tente) -> str:
        tipo = getattr(no, "tipo", DESCONHECIDO)
        if tipo.eh_unidade:
            tipo = T_ANY

        def corpo() -> None:
            self._linha("try {")
            self.nivel += 1
            self._comando_com_retorno(no.corpo, tipo)
            self.nivel -= 1
            for captura in no.capturas:
                tipo_exc = self._tipo_java(self._mapear_tipo_simples(captura.tipo))
                self._linha(f"}} catch ({tipo_exc} {nome_java(captura.nome)}) {{")
                self.nivel += 1
                self._comando_com_retorno(captura.corpo, tipo)
                self.nivel -= 1
            if no.finalmente is not None:
                self._linha("} finally {")
                self.nivel += 1
                self._comando(no.finalmente)
                self.nivel -= 1
            self._linha("}")

        texto = self._capturar(corpo)
        return self._iife(texto, tipo)
