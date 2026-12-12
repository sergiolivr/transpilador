#!/usr/bin/env python3
"""Testes de ponta a ponta do transpilador Kotlin -> Java.

Para cada caso em testes/casos:
  1. transpila o .kt;
  2. compila o Java gerado com javac;
  3. executa com java (usando .entrada.txt, se existir);
  4. compara a saída com .esperado.txt.

Também compila e executa os exemplos 01-09 e 11-13 de exemplos-origem.
Os exemplos 10 e 14 usam delegação/DSL/extensões e são limitações documentadas.
"""

from __future__ import annotations

import difflib
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from transpilador.analisador_tipos import AnalisadorTipos
from transpilador.gerador_java import GeradorJava
from transpilador.lexer import AnalisadorLexico
from transpilador.parser import AnalisadorSintatico
from transpilar import localizar_jdk

CASOS = RAIZ / "testes" / "casos"
BUILD = RAIZ / "testes" / "build"
RUNTIME = RAIZ / "transpilador" / "runtime" / "Kt.java"

EXEMPLOS_OK = [
    "01_hello_world_paradigmas.kt",
    "02_tipos_dados_e_variaveis.kt",
    "03_estruturas_condicionais.kt",
    "04_estruturas_repeticao_e_desvios.kt",
    "05_expressoes_e_sobrecarga_operadores.kt",
    "06_subprogramas_e_passagem_parametros.kt",
    "07_funcoes_alta_ordem_e_lambdas.kt",
    "08_colecoes_e_estruturas_dados.kt",
    "09_orientacao_objetos_e_classes.kt",
    "11_tratamento_excecoes_e_recursos.kt",
    "12_concorrencia_e_sincronizacao.kt",
    "13_tratamento_eventos_e_reatividade.kt",
]


def transpilar(arquivo: Path, destino: Path) -> tuple[bool, str]:
    codigo = arquivo.read_text(encoding="utf-8")
    try:
        tokens = AnalisadorLexico(codigo).analisar()
        programa = AnalisadorSintatico(tokens, codigo).analisar()
        info = AnalisadorTipos(programa).analisar()
        gerador = GeradorJava(programa, info)
        resultado = gerador.gerar()
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"

    destino.mkdir(parents=True, exist_ok=True)
    (destino / f"{resultado.nome_classe}.java").write_text(resultado.codigo, encoding="utf-8")
    shutil.copyfile(RUNTIME, destino / "Kt.java")
    return True, resultado.nome_classe


def compilar_e_executar(
    destino: Path, nome_classe: str, entrada: str | None, javac: Path, java: Path
) -> tuple[bool, str]:
    classes = destino / "classes"
    classes.mkdir(exist_ok=True)
    compilacao = subprocess.run(
        [
            str(javac),
            "-encoding",
            "UTF-8",
            "-d",
            str(classes),
            str(destino / f"{nome_classe}.java"),
            str(destino / "Kt.java"),
        ],
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )
    if compilacao.returncode != 0:
        return False, "javac falhou:\n" + compilacao.stderr

    execucao = subprocess.run(
        [
            str(java),
            "-Dfile.encoding=UTF-8",
            "-Dstdout.encoding=UTF-8",
            "-cp",
            str(classes),
            nome_classe,
        ],
        input=entrada,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        timeout=60,
    )
    if execucao.returncode != 0:
        return False, f"execução falhou ({execucao.returncode}):\n{execucao.stderr}"
    return True, execucao.stdout


def comparar(nome: str, obtido: str, esperado: str) -> bool:
    if obtido == esperado:
        return True
    print(f"\n[FALHA] saída diferente em {nome}")
    diferenca = difflib.unified_diff(
        esperado.splitlines(),
        obtido.splitlines(),
        fromfile="esperado",
        tofile="obtido",
        lineterm="",
    )
    print("\n".join(diferenca))
    print("Obtido (repr):", repr(obtido))
    print("Esperado (repr):", repr(esperado))
    return False


def main() -> int:
    javac, java = localizar_jdk()
    if javac is None or java is None:
        print("ERRO: javac/java não encontrados. Coloque um JDK em tools/ ou no PATH.")
        return 2

    if BUILD.exists():
        shutil.rmtree(BUILD)

    falhas = 0
    total = 0

    # 1) casos com saída esperada
    for arquivo in sorted(CASOS.glob("*.kt")):
        total += 1
        nome = arquivo.stem
        destino = BUILD / "casos" / nome
        ok, resultado = transpilar(arquivo, destino)
        if not ok:
            print(f"[FALHA] transpilação de {nome}: {resultado}")
            falhas += 1
            continue
        nome_classe = resultado
        entrada_path = arquivo.with_suffix(".entrada.txt")
        entrada = entrada_path.read_text(encoding="utf-8") if entrada_path.exists() else None
        ok, saida = compilar_e_executar(destino, nome_classe, entrada, javac, java)
        if not ok:
            print(f"[FALHA] {nome}: {saida}")
            falhas += 1
            continue
        esperado_path = arquivo.with_suffix(".esperado.txt")
        if esperado_path.exists():
            esperado = esperado_path.read_text(encoding="utf-8")
            # normaliza apenas diferenças de fim de linha
            esperado = esperado.replace("\r\n", "\n")
            obtido = saida.replace("\r\n", "\n")
            if not comparar(nome, obtido, esperado):
                falhas += 1
                continue
        print(f"[ok] caso {nome}")

    # 2) exemplos fornecidos (compilação + execução)
    for nome_arquivo in EXEMPLOS_OK:
        total += 1
        arquivo = RAIZ / "exemplos-origem" / nome_arquivo
        if not arquivo.exists():
            print(f"[FALHA] exemplo ausente: {nome_arquivo}")
            falhas += 1
            continue
        destino = BUILD / "exemplos" / arquivo.stem
        ok, resultado = transpilar(arquivo, destino)
        if not ok:
            print(f"[FALHA] transpilação do exemplo {nome_arquivo}: {resultado}")
            falhas += 1
            continue
        ok, saida = compilar_e_executar(destino, resultado, None, javac, java)
        if not ok:
            print(f"[FALHA] exemplo {nome_arquivo}: {saida}")
            falhas += 1
            continue
        print(f"[ok] exemplo {nome_arquivo}")

    print(f"\nResultado: {total - falhas}/{total} testes passaram.")
    return 0 if falhas == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
