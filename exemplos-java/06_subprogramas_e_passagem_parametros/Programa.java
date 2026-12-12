import java.io.*;
import java.util.*;
import java.util.function.*;
import java.util.regex.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.locks.*;

public class Programa {
    public static int calcularIndentacao(int nivel, int tamanhoEspaco) {
        return (nivel * tamanhoEspaco);
    }

    public static String gerarEspacos(int quantidade) {
        return Kt.repeat(" ", quantidade);
    }

    public static String formatarDeclaracaoVariavel(String nome, String tipo, String valorInicial, boolean ehConstante, int alinhamentoColunas) {
        final String prefixo = (ehConstante ? "const val" : "val");
        final String inicializacao = (!Kt.eq(valorInicial, null) ? (" = " + String.valueOf(valorInicial)) : "");
        final String declaracao = (String.valueOf(prefixo) + " " + String.valueOf(nome) + ": " + String.valueOf(tipo) + String.valueOf(inicializacao) + ";");
        return Kt.padEnd(declaracao, alinhamentoColunas);
    }

    public static void tentarModificarPrimitivo(int mutavel) {
        final int novoValorLocal = (mutavel + 1);
        System.out.println(("    Dentro da função: valor local calculado = " + String.valueOf(novoValorLocal)));
    }

    public static void modificarObjetoPorReferencia(BufferDeCodigo buffer) {
        buffer.anexarLinha("  // Linha injetada pela função modificarObjetoPorReferencia");
        buffer.anexarLinha("  int resultado = 42;");
    }

    public static void main() {
        System.out.println("==================================================");
        System.out.println("     SUBPROGRAMAS E PASSAGEM DE PARÂMETROS        ");
        System.out.println("==================================================\n");
        System.out.println(">>> 1. FUNÇÕES DE EXPRESSÃO ÚNICA (SINGLE-EXPRESSION):");
        final int espacosNivel2 = calcularIndentacao(2, 4);
        System.out.println(("  Indentação para nível 2 (padrão 4 espaços): " + String.valueOf(espacosNivel2) + " espaços"));
        final int espacosCustom = calcularIndentacao(3, 2);
        System.out.println(("  Indentação para nível 3 (customizado 2 espaços): " + String.valueOf(espacosCustom) + " espaços\n"));
        System.out.println(">>> 2. VALORES PADRÃO E ARGUMENTOS NOMEADOS:");
        final String decl1 = formatarDeclaracaoVariavel("idade", "Int", "25", false, 0);
        System.out.println(("  Chamada posicional: " + String.valueOf(decl1)));
        final String decl2 = formatarDeclaracaoVariavel("MENSAGEM_PADRAO", "String", "\"Sucesso\"", true, 0);
        System.out.println(("  Chamada nomeada fora de ordem: " + String.valueOf(decl2) + "\n"));
        System.out.println(">>> 3. MODELO DE PASSAGEM DE PARÂMETROS:");
        System.out.println("  A) Tipos Primitivos (Passagem por valor da cópia do dado):");
        final int contadorOriginal = 10;
        System.out.println(("    Antes da chamada: contadorOriginal = " + String.valueOf(contadorOriginal)));
        tentarModificarPrimitivo(contadorOriginal);
        System.out.println(("    Após a chamada:   contadorOriginal = " + String.valueOf(contadorOriginal) + " (permanece inalterado!)\n"));
        System.out.println("  B) Objetos (Passagem por cópia do valor da referência):");
        final BufferDeCodigo bufferPrograma = new BufferDeCodigo("");
        bufferPrograma.anexarLinha("// Cabeçalho do programa em C gerado");
        System.out.println("    Conteúdo do buffer ANTES da função:");
        System.out.println("    -----------------------------------");
        System.out.println(bufferPrograma.toString());
        modificarObjetoPorReferencia(bufferPrograma);
        System.out.println("    Conteúdo do buffer DEPOIS da função:");
        System.out.println("    -----------------------------------");
        System.out.println(bufferPrograma.toString());
        System.out.println("\n==================================================");
        System.out.println("Conclusão: Em Kotlin os parâmetros são sempre 'val'.");
        System.out.println("Não há ponteiros manuais, nem passagem por referência nua.");
        System.out.println("==================================================");
    }

    public static final class BufferDeCodigo {
        public String conteudo;
        public BufferDeCodigo(String conteudo) {
            this.conteudo = conteudo;
        }

        public void anexarLinha(String linha) {
            conteudo += (String.valueOf(linha) + "\n");
        }

        @Override
        public String toString() {
            return Kt.trimEnd(conteudo);
        }

    }


    public static void main(String[] args) {
        main();
    }
}
