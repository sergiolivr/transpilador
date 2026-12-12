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
        System.out.println("     EXPRESSÕES E SOBRECARGA DE OPERADORES        ");
        System.out.println("==================================================\n");
        System.out.println(">>> 1. PRECEDÊNCIA E ASSOCIATIVIDADE DE OPERADORES:");
        final int a = 10;
        final int b = 5;
        final int c = 2;
        final int exp1 = (a + (b * c));
        System.out.println(("  Precedência: a + b * c = " + String.valueOf(a) + " + " + String.valueOf(b) + " * " + String.valueOf(c) + " = " + String.valueOf(exp1)));
        final int exp2 = ((a - b) + c);
        System.out.println(("  Associatividade (esq -> dir): a - b + c = " + String.valueOf(a) + " - " + String.valueOf(b) + " + " + String.valueOf(c) + " = " + String.valueOf(exp2)));
        final boolean expLogica = (((a > b) && (b > c)) || (a == 0));
        System.out.println(("  Expressão lógica complexa: " + String.valueOf(expLogica) + "\n"));
        System.out.println(">>> 2. SOBRECARGA DE OPERADORES ARITMÉTICOS (+, *, - unário):");
        final CustoNoAST custoNoLiteral = new CustoNoAST(2, 8, "LiteralNum");
        final CustoNoAST custoNoIdentificador = new CustoNoAST(4, 16, "Identificador");
        final CustoNoAST custoTotalNos = (custoNoLiteral.plus(custoNoIdentificador));
        System.out.println(("  Custo somado (+): " + String.valueOf(custoTotalNos)));
        final CustoNoAST custoExpandido = (custoTotalNos.times(3));
        System.out.println(("  Custo multiplicado (* 3): " + String.valueOf(custoExpandido)));
        final CustoNoAST diferencaEconomia = custoNoLiteral.unaryMinus();
        System.out.println(("  Crédito de economia (- unário): " + String.valueOf(diferencaEconomia) + "\n"));
        System.out.println(">>> 3. SOBRECARGA DE COMPARAÇÃO (compareTo -> <, >, ==):");
        System.out.println(("  No Literal (" + String.valueOf(custoNoLiteral) + ") < No Identificador (" + String.valueOf(custoNoIdentificador) + ")? " + String.valueOf((custoNoLiteral.compareTo(custoNoIdentificador) < 0))));
        System.out.println(("  No Expandido (" + String.valueOf(custoExpandido) + ") > No Total (" + String.valueOf(custoTotalNos) + ")? " + String.valueOf((custoExpandido.compareTo(custoTotalNos) > 0)) + "\n"));
        System.out.println(">>> 4. ACESSO INDEXADO ([]) E OPERADOR IN (contains):");
        System.out.println(("  Acessando métrica via colchetes custoTotalNos[0] (CPU): " + String.valueOf(custoTotalNos.get(0)) + " ciclos"));
        System.out.println(("  Acessando métrica via colchetes custoTotalNos[1] (Memória): " + String.valueOf(custoTotalNos.get(1)) + " bytes"));
        final TabelaSimbolosReservados tabela = new TabelaSimbolosReservados(Kt.<String>listOf("fun", "val", "var", "transpile", "emit"));
        System.out.println(("  A palavra 'transpile' está na tabela ('in')? " + String.valueOf(tabela.contains("transpile"))));
        System.out.println(("  A palavra 'goto' está na tabela ('in')? " + String.valueOf(tabela.contains("goto"))));
        System.out.println("\n==================================================");
        System.out.println("Conclusão: Em Kotlin a sobrecarga é segura e explícita,");
        System.out.println("permitindo criar DSLs matemáticas e semânticas legíveis.");
        System.out.println("==================================================");
    }

    public static final class CustoNoAST implements Comparable<CustoNoAST> {
        public final int ciclosCpu;
        public final int memoriaBytes;
        public final String descricao;
        public CustoNoAST(int ciclosCpu, int memoriaBytes, String descricao) {
            this.ciclosCpu = ciclosCpu;
            this.memoriaBytes = memoriaBytes;
            this.descricao = descricao;
        }

        public CustoNoAST plus(CustoNoAST outro) {
            return new CustoNoAST((this.ciclosCpu + outro.ciclosCpu), (this.memoriaBytes + outro.memoriaBytes), (String.valueOf(this.descricao) + " + " + String.valueOf(outro.descricao)));
        }

        public CustoNoAST times(int fatorOtimizacao) {
            return new CustoNoAST((this.ciclosCpu * fatorOtimizacao), (this.memoriaBytes * fatorOtimizacao), ("(" + String.valueOf(this.descricao) + " * " + String.valueOf(fatorOtimizacao) + ")"));
        }

        public CustoNoAST unaryMinus() {
            return new CustoNoAST((-this.ciclosCpu), (-this.memoriaBytes), ("-(" + String.valueOf(this.descricao) + ")"));
        }

        @Override
        public int compareTo(CustoNoAST other) {
            final int pesoEste = ((this.ciclosCpu * 2) + this.memoriaBytes);
            final int pesoOutro = ((other.ciclosCpu * 2) + other.memoriaBytes);
            return Kt.compare(pesoEste, pesoOutro);
        }

        public int get(int indice) {
            return ((java.util.function.Supplier<Integer>) (() -> {
                if ((Kt.eq(indice, 0))) {
                    return ciclosCpu;
                } else if ((Kt.eq(indice, 1))) {
                    return memoriaBytes;
                } else {
                    throw new IndexOutOfBoundsException(("Índice de métrica inválido: " + String.valueOf(indice) + " (use 0 para CPU, 1 para Memória)"));
                }
            })).get();
        }

        @Override
        public String toString() {
            return "CustoNoAST(" + "ciclosCpu=" + ciclosCpu + ", " + "memoriaBytes=" + memoriaBytes + ", " + "descricao=" + descricao + ")";
        }

        @Override
        public boolean equals(Object o) {
            if (this == o) return true;
            if (!(o instanceof CustoNoAST)) return false;
            CustoNoAST that = (CustoNoAST) o;
            return Objects.equals(ciclosCpu, that.ciclosCpu) && Objects.equals(memoriaBytes, that.memoriaBytes) && Objects.equals(descricao, that.descricao);
        }

        @Override
        public int hashCode() {
            return Objects.hash(ciclosCpu, memoriaBytes, descricao);
        }

        public CustoNoAST copy(int ciclosCpu, int memoriaBytes, String descricao) {
            return new CustoNoAST(ciclosCpu, memoriaBytes, descricao);
        }

        public int component1() {
            return ciclosCpu;
        }

        public int component2() {
            return memoriaBytes;
        }

        public String component3() {
            return descricao;
        }

    }

    public static final class TabelaSimbolosReservados {
        public final List<String> palavras;
        public TabelaSimbolosReservados(List<String> palavras) {
            this.palavras = palavras;
        }

        public boolean contains(String palavra) {
            return palavras.contains(Kt.lowercase(palavra));
        }

    }


    public static void main(String[] args) {
        main();
    }
}
