import java.io.*;
import java.util.*;
import java.util.function.*;
import java.util.regex.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.locks.*;

public class Programa {
    public static void main() {
        System.out.println("==================================================");
        System.out.println("     ESTRUTURAS DE REPETIÇÃO E DESVIOS DE FLUXO   ");
        System.out.println("==================================================\n");
        System.out.println(">>> 1. LAÇO FOR COM INTERVALOS (RANGES, UNTIL, DOWNTO, STEP):");
        System.out.print("  Faixa inclusiva (1..5): ");
        for (int i = 1; i <= 5; i++) {
            {
                System.out.print((String.valueOf(i) + " "));
            }
        }
        System.out.println();
        System.out.print("  Faixa com limite aberto (0 until 5): ");
        for (int i = 0; i < 5; i++) {
            {
                System.out.print((String.valueOf(i) + " "));
            }
        }
        System.out.println();
        System.out.print("  Regressão com passo alternado (10 downTo 2 step 2): ");
        for (int i = 10; i >= 2; i -= 2) {
            {
                System.out.print((String.valueOf(i) + " "));
            }
        }
        System.out.println("\n");
        System.out.println(">>> 2. FOR COM ITERAÇÃO SOBRE COLEÇÕES E ÍNDICES (withIndex):");
        final List<String> fasesCompilador = Kt.<String>listOf("Lexer", "Parser", "Semantic", "Optimizer", "CodeGen");
        for (var __par1 : Kt.withIndex(fasesCompilador)) {
            int indice = __par1.index;
            String fase = __par1.value;
            {
                System.out.println(("  Fase [" + String.valueOf(indice) + "]: " + String.valueOf(fase)));
            }
        }
        System.out.println();
        System.out.println(">>> 3. LAÇOS WHILE E DO-WHILE:");
        int bufferBytesRestantes = 12;
        System.out.println("  [while] Processando buffer de entrada:");
        while ((bufferBytesRestantes > 0)) {
            {
                bufferBytesRestantes -= 4;
                System.out.println(("    Consumidos 4 bytes. Restantes no buffer: " + String.valueOf(bufferBytesRestantes)));
            }
        }
        int tentativasReconexao = 0;
        System.out.println("  [do-while] Garantindo pelo menos uma checagem de integridade:");
        do {
            {
                tentativasReconexao++;
                System.out.println(("    Tentativa de sincronização #" + String.valueOf(tentativasReconexao) + " executada."));
            }
        } while ((tentativasReconexao < 1));
        System.out.println();
        System.out.println(">>> 4. DESVIOS COM BREAK E CONTINUE:");
        final List<String> linhasCodigo = Kt.<String>listOf("val x = 10", "// Comentário simples de linha", "val y = 20", "/* Início de bloco */", "// Outro comentário", "return x + y", "val zInatingivel = 99");
        System.out.println("  Filtrando e processando linhas:");
        for (String linha : linhasCodigo) {
            {
                if (Kt.trim(linha).startsWith("//")) {
                    {
                        System.out.println("    [PULADO - CONTINUE] Linha de comentário ignorada.");
                        continue;
                    }
                }
                if (linha.contains("return")) {
                    {
                        System.out.println(("    [FINALIZADO - BREAK] Comando de saída encontrado: '" + String.valueOf(linha) + "'"));
                        break;
                    }
                }
                System.out.println(("    Processando instrução: '" + String.valueOf(linha) + "'"));
            }
        }
        System.out.println();
        System.out.println(">>> 5. DESVIOS ROTULADOS (LABELED BREAK & CONTINUE):");
        final char[][] matrizCaracteres = Kt.<char[]>arrayOf(Kt.charArrayOf('v', 'a', 'l', ' ', 'a'), Kt.charArrayOf('/', '*', 'X', '*', '/'), Kt.charArrayOf('v', 'a', 'r', ' ', 'b'), Kt.charArrayOf('e', 'n', 'd', '!', '!'));
        System.out.println("  Buscando e saltando estruturas via rótulo 'varreduraLinhas@':");
        varreduraLinhas:
        for (var __par2 : Kt.withIndex(matrizCaracteres)) {
            int numLinha = __par2.index;
            char[] linhaChars = __par2.value;
            {
                for (var __par3 : Kt.withIndex(linhaChars)) {
                    int numCol = __par3.index;
                    char c = __par3.value;
                    {
                        if ((((c == '/') && ((numCol + 1) < linhaChars.length)) && (linhaChars[(numCol + 1)] == '*'))) {
                            {
                                System.out.println(("    -> Linha " + String.valueOf(numLinha) + " descartada (comentário em bloco detectado)."));
                                continue varreduraLinhas;
                            }
                        }
                        if ((c == '!')) {
                            {
                                System.out.println(("    -> Parada crítica acionada na linha " + String.valueOf(numLinha) + ", coluna " + String.valueOf(numCol) + ". Abortando matriz."));
                                break varreduraLinhas;
                            }
                        }
                    }
                }
                System.out.println(("    Linha " + String.valueOf(numLinha) + " analisada com sucesso: " + String.valueOf(new String(linhaChars))));
            }
        }
        System.out.println("\n==================================================");
        System.out.println("Conclusão: Rótulos (labels) evitam variáveis booleanas de controle");
        System.out.println("e tornam a navegação em laços aninhados explícita e limpa.");
        System.out.println("==================================================");
    }


    public static void main(String[] args) {
        main();
    }
}
