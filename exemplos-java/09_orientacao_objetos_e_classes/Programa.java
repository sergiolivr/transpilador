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
        System.out.println("      ORIENTAÇÃO A OBJETOS, HERANÇA E OBJETOS     ");
        System.out.println("==================================================\n");
        System.out.println(">>> 1. CONSTRUTORES E INSTANCIAÇÃO POLIMÓRFICA:");
        final NoLiteral literal1 = FabricaDeNosAST.criarLiteral(1, 10);
        final NoLiteral literal2 = FabricaDeNosAST.criarLiteral(1, 20);
        final NoLiteral literalFlutuante = new NoLiteral(2, 3.1415);
        System.out.println(("  Literal 1: " + String.valueOf(literal1.transcompilarParaC())));
        System.out.println(("  Literal 2: " + String.valueOf(literal2.transcompilarParaC())));
        System.out.println(("  Literal Flutuante: " + String.valueOf(literalFlutuante.transcompilarParaC()) + "\n"));
        System.out.println(">>> 2. HIERARQUIA POLIMÓRFICA DA AST:");
        final NoOperacaoBinaria expressaoSoma = FabricaDeNosAST.criarSoma(3, literal1, literal2);
        final NoOperacaoBinaria expressaoComposta = new NoOperacaoBinaria(4, expressaoSoma, "*", literalFlutuante);
        System.out.println("  Código C gerado pelo método transcompilarParaC():");
        System.out.println("  ------------------------------------------------");
        System.out.println(("  printf(\"%f\\n\", " + String.valueOf(expressaoComposta.transcompilarParaC()) + ");\n"));
        System.out.println("  Estrutura da Árvore (chamada polimórfica com indentação):");
        expressaoComposta.imprimirArvore(0);
        System.out.println();
        System.out.println(">>> 3. DATA CLASSES:");
        final MetadadosAST metaOriginal = new MetadadosAST("Kotlin-2.0-Grammar", 5, false);
        final MetadadosAST metaAtualizado = metaOriginal.copy(metaOriginal.versaoGramatica, metaOriginal.totalNos, true);
        System.out.println(("  Metadados Originais:  " + String.valueOf(metaOriginal)));
        System.out.println(("  Metadados Atualizados: " + String.valueOf(metaAtualizado)));
        System.out.println(("  São iguais? " + String.valueOf(Kt.eq(metaOriginal, metaAtualizado)) + "\n"));
        System.out.println(">>> 4. PADRÃO SINGLETON COM 'object':");
        System.out.println(("  Total de nós gerados pela fábrica única: " + String.valueOf(FabricaDeNosAST.totalCriados())));
        System.out.println("\n==================================================");
        System.out.println("Conclusão: O modelo de orientação a objetos de Kotlin é limpo,");
        System.out.println("seguro por padrão (classes fechadas por padrão) e expressivo.");
        System.out.println("==================================================");
    }

    public static interface NoAST {
        int getLinhaFonte();
        public String transcompilarParaC();

        public default void imprimirArvore(int nivel) {
            final String indentacao = Kt.repeat("  ", nivel);
            System.out.println((String.valueOf(indentacao) + "* [Linha " + String.valueOf(getLinhaFonte()) + "] " + String.valueOf(this.getClass().getSimpleName()) + ": " + String.valueOf(transcompilarParaC())));
        }

    }

    public static class NoExpressao implements NoAST {
        public final int linhaFonte;
        public final String tipoRetorno;
        public NoExpressao(int linhaFonte, String tipoRetorno) {
            this.linhaFonte = linhaFonte;
            this.tipoRetorno = tipoRetorno;
        }

        @Override
        public int getLinhaFonte() {
            return linhaFonte;
        }

        public String obterTipo() {
            return tipoRetorno;
        }

        @Override
        public String transcompilarParaC() {
            return ("/* expressao generica (" + String.valueOf(tipoRetorno) + ") */");
        }

    }

    public static final class NoLiteral extends NoExpressao {
        public final double valor;
        public NoLiteral(int linhaFonte, double valor) {
            super(linhaFonte, "double");
            this.valor = valor;
        }

        public NoLiteral(int linhaFonte, int valorInt) {
            this(linhaFonte, Kt.toDouble(valorInt));
        }

        @Override
        public String transcompilarParaC() {
            return (((valor % 1.0) == 0.0) ? String.valueOf(Kt.toLong(valor)) : String.valueOf(valor));
        }

    }

    public static final class NoOperacaoBinaria extends NoExpressao {
        public final NoExpressao esquerda;
        public final String operador;
        public final NoExpressao direita;
        public NoOperacaoBinaria(int linhaFonte, NoExpressao esquerda, String operador, NoExpressao direita) {
            super(linhaFonte, "double");
            this.esquerda = esquerda;
            this.operador = operador;
            this.direita = direita;
        }

        @Override
        public String transcompilarParaC() {
            return ("(" + String.valueOf(esquerda.transcompilarParaC()) + " " + String.valueOf(operador) + " " + String.valueOf(direita.transcompilarParaC()) + ")");
        }

        @Override
        public void imprimirArvore(int nivel) {
            final String indentacao = Kt.repeat("  ", nivel);
            System.out.println((String.valueOf(indentacao) + "+ Operador: '" + String.valueOf(operador) + "' (Linha " + String.valueOf(getLinhaFonte()) + ")"));
            esquerda.imprimirArvore((nivel + 1));
            direita.imprimirArvore((nivel + 1));
        }

    }

    public static final class MetadadosAST {
        public final String versaoGramatica;
        public final int totalNos;
        public final boolean otimizado;
        public MetadadosAST(String versaoGramatica, int totalNos, boolean otimizado) {
            this.versaoGramatica = versaoGramatica;
            this.totalNos = totalNos;
            this.otimizado = otimizado;
        }

        @Override
        public String toString() {
            return "MetadadosAST(" + "versaoGramatica=" + versaoGramatica + ", " + "totalNos=" + totalNos + ", " + "otimizado=" + otimizado + ")";
        }

        @Override
        public boolean equals(Object o) {
            if (this == o) return true;
            if (!(o instanceof MetadadosAST)) return false;
            MetadadosAST that = (MetadadosAST) o;
            return Objects.equals(versaoGramatica, that.versaoGramatica) && Objects.equals(totalNos, that.totalNos) && Objects.equals(otimizado, that.otimizado);
        }

        @Override
        public int hashCode() {
            return Objects.hash(versaoGramatica, totalNos, otimizado);
        }

        public MetadadosAST copy(String versaoGramatica, int totalNos, boolean otimizado) {
            return new MetadadosAST(versaoGramatica, totalNos, otimizado);
        }

        public String component1() {
            return versaoGramatica;
        }

        public int component2() {
            return totalNos;
        }

        public boolean component3() {
            return otimizado;
        }

    }

    public static class FabricaDeNosAST {
        private static int contadorNosCriados = 0;
        public static NoLiteral criarLiteral(int linha, int valor) {
            contadorNosCriados++;
            return new NoLiteral(linha, valor);
        }

        public static NoOperacaoBinaria criarSoma(int linha, NoExpressao esq, NoExpressao dir) {
            contadorNosCriados++;
            return new NoOperacaoBinaria(linha, esq, "+", dir);
        }

        public static int totalCriados() {
            return contadorNosCriados;
        }

    }


    public static void main(String[] args) {
        main();
    }
}
