#!/usr/bin/env python3
"""Transpilador Kotlin -> Java.

Uso:
    python transpilar.py arquivo.kt
    python transpilar.py arquivo.kt --executar
    python transpilar.py --lote exemplos-origem --saida exemplos-java
    python transpilar.py arquivo.kt --tokens
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from transpilador.analisador_tipos import AnalisadorTipos
from transpilador.erros import ErroTranspilacao
from transpilador.gerador_java import GeradorJava
from transpilador.lexer import AnalisadorLexico
from transpilador.parser import AnalisadorSintatico
from transpilador.tokens import ParteExpressao, ParteTexto, TipoToken

RAIZ = Path(__file__).resolve().parent
RUNTIME = RAIZ / "transpilador" / "runtime" / "Kt.java"


def localizar_jdk() -> tuple[Path | None, Path | None]:
    """Retorna (javac, java), procurando no PATH e na pasta tools/."""
    javac = shutil.which("javac")
    java = shutil.which("java")
    if javac and java:
        return Path(javac), Path(java)

    candidatos = []
    java_home = os.environ.get("JAVA_HOME")
    if java_home:
        candidatos.append(Path(java_home) / "bin")
    for pasta in sorted((RAIZ / "tools").glob("jdk-*")):
        candidatos.append(pasta / "bin")

    for pasta in candidatos:
        jc = pasta / ("javac.exe" if os.name == "nt" else "javac")
        jv = pasta / ("java.exe" if os.name == "nt" else "java")
        if jc.exists() and jv.exists():
            return jc, jv
    return None, None


def imprimir_tokens(tokens) -> None:
    print(f"{'LINHA':>5} {'COL':>4}  {'TIPO':<20} VALOR")
    for token in tokens:
        if token.tipo is TipoToken.TEXTO:
            partes = []
            for parte in token.partes or []:
                if isinstance(parte, ParteTexto):
                    partes.append(repr(parte.texto))
                elif isinstance(parte, ParteExpressao):
                    partes.append("${" + parte.codigo + "}")
            valor = " + ".join(partes)
        else:
            valor = repr(token.valor)
        print(f"{token.linha:>5} {token.coluna:>4}  {token.tipo.value:<20} {valor}")


def transpilar_arquivo(
    caminho: Path,
    pasta_saida: Path,
    compilar: bool,
    executar: bool,
    mostrar_tokens: bool,
    mostrar_ast: bool,
) -> bool:
    try:
        codigo = caminho.read_text(encoding="utf-8")
    except OSError as e:
        print(f"[erro] não foi possível ler {caminho}: {e}")
        return False

    try:
        tokens = AnalisadorLexico(codigo).analisar()
        if mostrar_tokens:
            imprimir_tokens(tokens)

        programa = AnalisadorSintatico(tokens, codigo).analisar()
        if mostrar_ast:
            for declaracao in programa.declaracoes:
                print(declaracao)
                print()

        info = AnalisadorTipos(programa).analisar()
        gerador = GeradorJava(programa, info)
        resultado = gerador.gerar()
    except ErroTranspilacao as e:
        print(f"\n{caminho.name}: {e}")
        return False
    except Exception as e:  # falha inesperada: mostra contexto
        print(f"\n{caminho.name}: erro interno: {type(e).__name__}: {e}")
        return False

    destino = pasta_saida / caminho.stem
    destino.mkdir(parents=True, exist_ok=True)
    arquivo_java = destino / f"{resultado.nome_classe}.java"
    arquivo_java.write_text(resultado.codigo, encoding="utf-8")

    # biblioteca de apoio
    if RUNTIME.exists():
        shutil.copyfile(RUNTIME, destino / "Kt.java")

    print(f"[ok] {caminho.name} -> {arquivo_java}")

    if compilar or executar:
        javac, java = localizar_jdk()
        if javac is None:
            print(
                "[erro] javac não encontrado. Instale um JDK 17+ ou coloque um JDK "
                "portátil em tools/ (veja o README)."
            )
            return False
        classes = destino / "classes"
        classes.mkdir(exist_ok=True)
        comando = [
            str(javac),
            "-encoding",
            "UTF-8",
            "-d",
            str(classes),
            str(arquivo_java),
            str(destino / "Kt.java"),
        ]
        processo = subprocess.run(comando, text=True, capture_output=True, encoding="utf-8", errors="replace")
        if processo.returncode != 0:
            print(f"[erro] javac falhou para {caminho.name}:")
            print(processo.stderr)
            return False
        print(f"[ok] javac: {destino / 'classes'}")

        if executar:
            assert java is not None
            execucao = subprocess.run(
                [str(java), "-Dfile.encoding=UTF-8", "-Dstdout.encoding=UTF-8", "-cp", str(classes), resultado.nome_classe],
                text=True,
            )
            if execucao.returncode != 0:
                print(f"[erro] execução falhou (código {execucao.returncode})")
                return False
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Transpilador Kotlin -> Java",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("arquivo", nargs="?", help="arquivo .kt de entrada")
    parser.add_argument("--lote", metavar="PASTA", help="transpila todos os .kt de uma pasta")
    parser.add_argument("--saida", default="exemplos-java", help="pasta de saída (padrão: exemplos-java)")
    parser.add_argument("--compilar", action="store_true", help="compila o Java gerado com javac")
    parser.add_argument("--executar", action="store_true", help="compila e executa o programa gerado")
    parser.add_argument("--tokens", action="store_true", help="imprime a lista de tokens")
    parser.add_argument("--ast", action="store_true", help="imprime a AST")
    args = parser.parse_args(argv)

    pasta_saida = Path(args.saida)
    if not pasta_saida.is_absolute():
        pasta_saida = RAIZ / pasta_saida

    arquivos: list[Path] = []
    if args.lote:
        pasta = Path(args.lote)
        if not pasta.is_absolute():
            pasta = RAIZ / pasta
        arquivos = sorted(pasta.glob("*.kt"))
        if not arquivos:
            print(f"nenhum arquivo .kt em {pasta}")
            return 1
    elif args.arquivo:
        arquivo = Path(args.arquivo)
        if not arquivo.is_absolute():
            arquivo = RAIZ / arquivo
        arquivos = [arquivo]
    else:
        parser.print_help()
        return 1

    sucessos = 0
    falhas = 0
    for arquivo in arquivos:
        ok = transpilar_arquivo(
            arquivo,
            pasta_saida,
            args.compilar,
            args.executar,
            args.tokens,
            args.ast,
        )
        if ok:
            sucessos += 1
        else:
            falhas += 1
        print()

    print(f"Resumo: {sucessos} sucesso(s), {falhas} falha(s).")
    return 0 if falhas == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
