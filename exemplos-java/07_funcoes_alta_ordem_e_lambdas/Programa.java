import java.io.*;
import java.util.*;
import java.util.function.*;
import java.util.regex.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.locks.*;

public class Programa {
    public static <T, R> List<R> executarPassoOtimizacao(String nomePasso, List<T> dados, Kt.F1<T, R> transformador) {
        System.out.println(("  [Pipeline] Executando passo '" + String.valueOf(nomePasso) + "' sobre " + String.valueOf(dados.size()) + " itens..."));
        return Kt.map(dados, transformador);
    }

    public static Kt.Pred1<InstrucaoIR> criarFiltroPorCustoMinimo(int custoMinimo) {
        return (InstrucaoIR instrucao) -> (instrucao.custoCiclos >= custoMinimo);
    }

    public static void main() {
        System.out.println("==================================================");
        System.out.println("      FUNÇÕES LAMBDA E DE ORDEM SUPERIOR (HOF)    ");
        System.out.println("==================================================\n");
        final List<InstrucaoIR> instrucoes = Kt.<InstrucaoIR>listOf(new InstrucaoIR(1, "LOAD", "R1", "x", false, 2), new InstrucaoIR(2, "ADD", "R1", "5", false, 1), new InstrucaoIR(3, "NOP", "0", null, true, 0), new InstrucaoIR(4, "STORE", "y", "R1", false, 3), new InstrucaoIR(5, "LOAD", "R2", "y", true, 2), new InstrucaoIR(6, "MUL", "R1", "R2", false, 4));
        System.out.println(">>> 1. PIPELINE DE TRANSFORMAÇÃO: FILTER E MAP");
        final List<InstrucaoIR> instrucoesVivas = Kt.filter(instrucoes, (it) -> (!it.ehMorta));
        System.out.println(("  Instruções vivas restantes: " + String.valueOf(instrucoesVivas.size())));
        final List<String> codigoLinear = Kt.map(instrucoesVivas, (InstrucaoIR inst) -> {
            final String ops = (!Kt.eq(inst.operando2, null) ? (String.valueOf(inst.operando1) + ", " + String.valueOf(inst.operando2)) : inst.operando1);
            return (String.valueOf(inst.comando) + " " + String.valueOf(ops));
        });
        Kt.forEach(codigoLinear, (String linha) -> System.out.println(("    ASM: " + String.valueOf(linha))));
        System.out.println();
        System.out.println(">>> 2. AGREGAÇÃO CUMULATIVA COM FOLD E REDUCE:");
        final int totalCiclosCpu = Kt.fold(instrucoesVivas, 0, (Integer acumulador, InstrucaoIR inst) -> (acumulador + inst.custoCiclos));
        System.out.println(("  Custo total acumulado das instruções vivas: " + String.valueOf(totalCiclosCpu) + " ciclos de CPU\n"));
        System.out.println(">>> 3. AGRUPAMENTO COM GROUPBY:");
        final Map<String, List<InstrucaoIR>> instrucoesPorComando = Kt.groupBy(instrucoes, (it) -> it.comando);
        Kt.forEachMap(instrucoesPorComando, (String comando, List<InstrucaoIR> lista) -> System.out.println(("  Comando '" + String.valueOf(comando) + "' aparece " + String.valueOf(lista.size()) + " vez(es)")));
        System.out.println();
        System.out.println(">>> 4. FUNÇÃO DE ALTA ORDEM PERSONALIZADA COM TRAILING LAMBDA:");
        final var relatorioOtimizado = executarPassoOtimizacao("Renomeação de Registradores", instrucoesVivas, (inst) -> ("No. " + String.valueOf(inst.id) + ": " + String.valueOf(inst.comando) + " (Custo: " + String.valueOf(inst.custoCiclos) + ")"));
        Kt.forEach(relatorioOtimizado, (it) -> System.out.println(("    " + String.valueOf(it))));
        System.out.println();
        System.out.println(">>> 5. RETORNANDO FUNÇÕES A PARTIR DE FUNÇÕES (CLOSURES):");
        final Kt.Pred1<InstrucaoIR> filtroInstrucoesPesadas = criarFiltroPorCustoMinimo(3);
        final List<InstrucaoIR> instrucoesCriticas = Kt.filter(instrucoesVivas, filtroInstrucoesPesadas);
        System.out.println("  Instruções críticas (custo >= 3 ciclos):");
        Kt.forEach(instrucoesCriticas, (it) -> System.out.println(("    -> " + String.valueOf(it.comando) + " com custo " + String.valueOf(it.custoCiclos))));
        System.out.println("\n==================================================");
        System.out.println("Conclusão: O suporte nativo a lambdas permite processar");
        System.out.println("estruturas do compilador com pipelines expressivos e puros.");
        System.out.println("==================================================");
    }

    public static final class InstrucaoIR {
        public final int id;
        public final String comando;
        public final String operando1;
        public final String operando2;
        public final boolean ehMorta;
        public final int custoCiclos;
        public InstrucaoIR(int id, String comando, String operando1, String operando2, boolean ehMorta, int custoCiclos) {
            this.id = id;
            this.comando = comando;
            this.operando1 = operando1;
            this.operando2 = operando2;
            this.ehMorta = ehMorta;
            this.custoCiclos = custoCiclos;
        }

        @Override
        public String toString() {
            return "InstrucaoIR(" + "id=" + id + ", " + "comando=" + comando + ", " + "operando1=" + operando1 + ", " + "operando2=" + operando2 + ", " + "ehMorta=" + ehMorta + ", " + "custoCiclos=" + custoCiclos + ")";
        }

        @Override
        public boolean equals(Object o) {
            if (this == o) return true;
            if (!(o instanceof InstrucaoIR)) return false;
            InstrucaoIR that = (InstrucaoIR) o;
            return Objects.equals(id, that.id) && Objects.equals(comando, that.comando) && Objects.equals(operando1, that.operando1) && Objects.equals(operando2, that.operando2) && Objects.equals(ehMorta, that.ehMorta) && Objects.equals(custoCiclos, that.custoCiclos);
        }

        @Override
        public int hashCode() {
            return Objects.hash(id, comando, operando1, operando2, ehMorta, custoCiclos);
        }

        public InstrucaoIR copy(int id, String comando, String operando1, String operando2, boolean ehMorta, int custoCiclos) {
            return new InstrucaoIR(id, comando, operando1, operando2, ehMorta, custoCiclos);
        }

        public int component1() {
            return id;
        }

        public String component2() {
            return comando;
        }

        public String component3() {
            return operando1;
        }

        public String component4() {
            return operando2;
        }

        public boolean component5() {
            return ehMorta;
        }

        public int component6() {
            return custoCiclos;
        }

    }


    public static void main(String[] args) {
        main();
    }
}
