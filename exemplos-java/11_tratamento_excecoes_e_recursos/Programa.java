import java.io.*;
import java.util.*;
import java.util.function.*;
import java.util.regex.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.locks.*;

public class Programa {
    public static int avaliarConstanteNumerica(String literalTexto) {
        final int valorResultado = ((java.util.function.Supplier<Integer>) (() -> {
            try {
                return Kt.toInt(literalTexto);
            } catch (NumberFormatException e) {
                System.out.println(("    [Catch] Falha ao converter '" + String.valueOf(literalTexto) + "': usando valor fallback padrão (0)."));
                return 0;
            } finally {
                {
                    System.out.println("    [Finally] Bloco de finalização executado.");
                }
            }
        })).get();
        return valorResultado;
    }

    public static void validarInstrucao(String instrucao, int numeroLinha) {
        if ((!instrucao.endsWith(";"))) {
            {
                throw new ErroSintaticoException("Ponto e vírgula ';' ausente no final da instrução.", numeroLinha, instrucao.length());
            }
        }
    }

    public static void main() {
        System.out.println("==================================================");
        System.out.println("     TRATAMENTO DE EXCEÇÕES E RECURSOS (.use)     ");
        System.out.println("==================================================\n");
        System.out.println(">>> 1. 'TRY' COMO EXPRESSÃO COM VALOR DE RETORNO:");
        final int numValido = avaliarConstanteNumerica("1024");
        System.out.println(("  Resultado 1: " + String.valueOf(numValido) + "\n"));
        final int numInvalido = avaliarConstanteNumerica("abc_token");
        System.out.println(("  Resultado 2: " + String.valueOf(numInvalido) + "\n"));
        System.out.println(">>> 2. CAPTURA DE EXCEÇÃO PERSONALIZADA (ERRO SINTÁTICO):");
        final String linhaInvalida = "val x: Int = 42";
        try {
            {
                System.out.println(("  Validando: '" + String.valueOf(linhaInvalida) + "'"));
                validarInstrucao(linhaInvalida, 15);
            }
        } catch (ErroSintaticoException e) {
            {
                System.out.println("  [FALHA SINTÁTICA CAPTURADA]");
                System.out.println(("    Mensagem: " + String.valueOf(e.getMessage())));
                System.out.println(("    Localização: Linha " + String.valueOf(e.linha) + ", Coluna " + String.valueOf(e.coluna)));
            }
        }
        System.out.println();
        System.out.println(">>> 3. GERENCIAMENTO AUTOMÁTICO DE RECURSOS COM '.use':");
        final String codigoSimulado = Kt.trimIndent("\n        // Programa simples\n        int a = 10;\n        int b = 20;\n    ");
        Kt.use(new BufferedReader(new StringReader(codigoSimulado)), (BufferedReader leitor) -> {
            System.out.println("  Lendo linhas protegidas por .use:");
            final String[] linha = {Kt.bufferedReadLine(leitor)};
            while (!Kt.eq(linha[0], null)) {
                {
                    System.out.println(("    > " + String.valueOf(linha[0])));
                    linha[0] = Kt.bufferedReadLine(leitor);
                }
            }
        });
        System.out.println();
        System.out.println("  Executando com recurso AutoCloseable:");
        Kt.use(new FluxoCodigoFonte("modulo_principal.kt"), (FluxoCodigoFonte fluxo) -> {
            System.out.println(("    Operando sobre o fluxo: " + String.valueOf(fluxo.lerLinha())));
            System.out.println("    Fim da leitura do bloco...");
        });
        System.out.println("\n==================================================");
        System.out.println("Conclusão: A ausência de exceções checadas e o bloco .use");
        System.out.println("reduzem a verbosidade sem abrir mão de segurança e liberação de recursos.");
        System.out.println("==================================================");
    }

    public static class ErroCompilacaoException extends RuntimeException {
        public final int linha;
        public final int coluna;
        public ErroCompilacaoException(String mensagem, int linha, int coluna) {
            super(("Erro na linha " + String.valueOf(linha) + ", coluna " + String.valueOf(coluna) + ": " + String.valueOf(mensagem)));
            this.linha = linha;
            this.coluna = coluna;
        }

    }

    public static final class ErroSintaticoException extends ErroCompilacaoException {
        public ErroSintaticoException(String mensagem, int linha, int coluna) {
            super(mensagem, linha, coluna);
        }

    }

    public static final class FluxoCodigoFonte implements AutoCloseable {
        public final String nomeArquivo;
        private boolean aberto;
        public FluxoCodigoFonte(String nomeArquivo) {
            this.nomeArquivo = nomeArquivo;
            this.aberto = true;
        }

        public String lerLinha() {
            if ((!aberto)) {
                throw new IllegalStateException("Fluxo já encerrado!");
            }
            return "val resultado = 100 / divisor";
        }

        @Override
        public void close() {
            aberto = false;
            System.out.println(("  [AutoCloseable] Recurso '" + String.valueOf(nomeArquivo) + "' liberado e fechado com segurança."));
        }

    }


    public static void main(String[] args) {
        main();
    }
}
