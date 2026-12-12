import java.io.*;
import java.util.*;
import java.util.function.*;
import java.util.regex.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.locks.*;

public class Programa {
    public static void demonstrarReferenciasVsPonteiros() {
        System.out.println("--- Demonstração: Referências vs Ponteiros Manuais ---");
        final Simbolo s1 = new Simbolo("taxaJuros", "Double", 0, false);
        final Simbolo s2 = s1;
        System.out.println(("s1 referencia objeto: " + String.valueOf(s1)));
        System.out.println(("s2 referencia objeto: " + String.valueOf(s2)));
        System.out.println(("s1 e s2 apontam para o mesmo objeto (referential equality '==='): " + String.valueOf((s1 == s2))));
        System.out.println("Gerenciamento de memória: Coleta automática de lixo (GC) ativa.\n");
    }

    public static void main() {
        System.out.println("==================================================");
        System.out.println("      COLEÇÕES, ESTRUTURAS DE DADOS E REFERÊNCIAS ");
        System.out.println("==================================================\n");
        System.out.println(">>> 1. ARRAYS:");
        final String[] tiposNativos = Kt.<String>arrayOf("Int", "Long", "Float", "Double", "Boolean", "String");
        System.out.println(("  Array de tipos suportados (" + String.valueOf(tiposNativos.length) + " tipos):"));
        Kt.forEachIndexed(tiposNativos, (Integer i, String tipo) -> System.out.println(("    [" + String.valueOf(i) + "] -> " + String.valueOf(tipo))));
        System.out.println();
        System.out.println(">>> 2. TABELA DE SÍMBOLOS COM SETS, MAPS E LISTAS:");
        final TabelaDeSimbolos tabelaGlobal = new TabelaDeSimbolos("Escopo_Global_Main");
        tabelaGlobal.declararSimbolo("limiteIteracoes", "Int", true);
        tabelaGlobal.declararSimbolo("nomeUsuario", "String", false);
        tabelaGlobal.declararSimbolo("saldoConta", "Double", false);
        tabelaGlobal.declararSimbolo("nomeUsuario", "String", false);
        System.out.println();
        final Simbolo consulta = tabelaGlobal.buscarSimbolo("saldoConta");
        System.out.println(("  Consulta por 'saldoConta': " + String.valueOf(consulta) + "\n"));
        System.out.println("  Símbolos ordenados para geração de quadro de pilha (Stack Frame):");
        for (Simbolo simbolo : tabelaGlobal.listarEmOrdem()) {
            {
                System.out.println(("    -> Endereço 0x" + String.valueOf(Kt.toStringRadix(simbolo.enderecoVirtual, 16)) + ": " + String.valueOf(simbolo.identificador) + " (" + String.valueOf(simbolo.tipo) + ")"));
            }
        }
        System.out.println();
        demonstrarReferenciasVsPonteiros();
        System.out.println("==================================================");
        System.out.println("Conclusão: O uso de coleções mutáveis e imutáveis");
        System.out.println("garante integridade sem os riscos de ponteiros crus.");
        System.out.println("==================================================");
    }

    public static final class Simbolo {
        public final String identificador;
        public final String tipo;
        public final int enderecoVirtual;
        public final boolean ehConstante;
        public Simbolo(String identificador, String tipo, int enderecoVirtual, boolean ehConstante) {
            this.identificador = identificador;
            this.tipo = tipo;
            this.enderecoVirtual = enderecoVirtual;
            this.ehConstante = ehConstante;
        }

        @Override
        public String toString() {
            return "Simbolo(" + "identificador=" + identificador + ", " + "tipo=" + tipo + ", " + "enderecoVirtual=" + enderecoVirtual + ", " + "ehConstante=" + ehConstante + ")";
        }

        @Override
        public boolean equals(Object o) {
            if (this == o) return true;
            if (!(o instanceof Simbolo)) return false;
            Simbolo that = (Simbolo) o;
            return Objects.equals(identificador, that.identificador) && Objects.equals(tipo, that.tipo) && Objects.equals(enderecoVirtual, that.enderecoVirtual) && Objects.equals(ehConstante, that.ehConstante);
        }

        @Override
        public int hashCode() {
            return Objects.hash(identificador, tipo, enderecoVirtual, ehConstante);
        }

        public Simbolo copy(String identificador, String tipo, int enderecoVirtual, boolean ehConstante) {
            return new Simbolo(identificador, tipo, enderecoVirtual, ehConstante);
        }

        public String component1() {
            return identificador;
        }

        public String component2() {
            return tipo;
        }

        public int component3() {
            return enderecoVirtual;
        }

        public boolean component4() {
            return ehConstante;
        }

    }

    public static final class TabelaDeSimbolos {
        public final String nomeEscopo;
        private final Set<String> identificadoresDeclarados;
        private final Map<String, Simbolo> mapaSimbolos;
        private final List<Simbolo> ordemDeclaracao;
        public TabelaDeSimbolos(String nomeEscopo) {
            this.nomeEscopo = nomeEscopo;
            this.identificadoresDeclarados = Kt.<String>mutableSetOf();
            this.mapaSimbolos = Kt.<String, Simbolo>mutableMapOf();
            this.ordemDeclaracao = Kt.<Simbolo>mutableListOf();
        }

        public boolean declararSimbolo(String identificador, String tipo, boolean ehConstante) {
            if (Kt.contains(identificadoresDeclarados, identificador)) {
                {
                    System.out.println(("  [AVISO SEMÂNTICO] Redeclaração inválida: identificador '" + String.valueOf(identificador) + "' já existe no escopo '" + String.valueOf(nomeEscopo) + "'."));
                    return false;
                }
            }
            final int endereco = (mapaSimbolos.size() * 4);
            final Simbolo novoSimbolo = new Simbolo(identificador, tipo, endereco, ehConstante);
            identificadoresDeclarados.add(identificador);
            mapaSimbolos.put(identificador, novoSimbolo);
            ordemDeclaracao.add(novoSimbolo);
            System.out.println(("  [OK] Símbolo declarado: '" + String.valueOf(identificador) + "' : " + String.valueOf(tipo) + " (Endereço: 0x" + String.valueOf(Kt.padStart(Kt.toStringRadix(endereco, 16), 4, '0')) + ")"));
            return true;
        }

        public Simbolo buscarSimbolo(String identificador) {
            return mapaSimbolos.get(identificador);
        }

        public List<Simbolo> listarEmOrdem() {
            return Kt.toList(ordemDeclaracao);
        }

    }


    public static void main(String[] args) {
        main();
    }
}
