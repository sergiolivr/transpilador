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
        System.out.println("      TRATAMENTO DE EVENTOS E PADRÃO OBSERVER     ");
        System.out.println("==================================================\n");
        System.out.println(">>> 1. BARRAMENTO DE EVENTOS COM SEALED CLASSES:");
        final BarramentoDeEventosCompilador barramento = new BarramentoDeEventosCompilador();
        barramento.registrarOuvinte((EventoCompilacao evento) -> {
            if ((((evento) instanceof EventoCompilacao.InicioCompilacao))) {
                {
                    System.out.println(("  [LOG-CONSOLE] Início da compilação na versão " + String.valueOf(((EventoCompilacao.InicioCompilacao) evento).versao)));
                }
            } else if ((((evento) instanceof EventoCompilacao.ModuloConcluido))) {
                {
                    System.out.println(("  [LOG-CONSOLE] Módulo '" + String.valueOf(((EventoCompilacao.ModuloConcluido) evento).nomeModulo) + "' concluído em " + String.valueOf(((EventoCompilacao.ModuloConcluido) evento).duracaoMs) + "ms"));
                }
            } else if ((((evento) instanceof EventoCompilacao.AlertaEmitido))) {
                {
                    System.out.println(("  [LOG-CONSOLE] AVISO na linha " + String.valueOf(((EventoCompilacao.AlertaEmitido) evento).linha) + ": " + String.valueOf(((EventoCompilacao.AlertaEmitido) evento).mensagem)));
                }
            } else if ((((evento) instanceof EventoCompilacao.CompilacaoFinalizada))) {
                {
                    final String resultado = (((EventoCompilacao.CompilacaoFinalizada) evento).sucesso ? "SUCESSO" : "FALHA");
                    System.out.println(("  [LOG-CONSOLE] Finalizado com " + String.valueOf(resultado) + " (" + String.valueOf(((EventoCompilacao.CompilacaoFinalizada) evento).totalErros) + " erros)."));
                }
            }
        });
        final int[] totalAlertas = {0};
        barramento.registrarOuvinte((EventoCompilacao evento) -> {
            if ((evento instanceof EventoCompilacao.AlertaEmitido)) {
                {
                    totalAlertas[0]++;
                    System.out.println(("    [METRICS-AGENT] Total de alertas acumulados: " + String.valueOf(totalAlertas[0])));
                }
            }
        });
        barramento.dispararEvento(new EventoCompilacao.InicioCompilacao("2.0.26", System.currentTimeMillis()));
        barramento.dispararEvento(new EventoCompilacao.ModuloConcluido("AnaliseLexica", 45));
        barramento.dispararEvento(new EventoCompilacao.AlertaEmitido("Variável declarada e nunca utilizada", 24));
        barramento.dispararEvento(new EventoCompilacao.ModuloConcluido("GeradorCodigoC", 112));
        barramento.dispararEvento(new EventoCompilacao.CompilacaoFinalizada(0, true));
        System.out.println();
        System.out.println(">>> 2. CALLBACKS COM INTERFACES FUNCIONAIS (ESTILO ANDROID / DESKTOP):");
        final MotorTranspilacao motor = new MotorTranspilacao((porcentagem, status) -> System.out.println(("  [Listener UI] Progresso: " + String.valueOf(porcentagem) + "% - " + String.valueOf(status))));
        motor.executar();
        System.out.println("\n==================================================");
        System.out.println("Conclusão: O modelo de eventos em Kotlin varia conforme");
        System.out.println("o ambiente, mas aproveita a concisão de lambdas e interfaces funcionais.");
        System.out.println("==================================================");
    }

    public static abstract class EventoCompilacao {
        public static final class InicioCompilacao extends EventoCompilacao {
            public final String versao;
            public final long timestamp;
            public InicioCompilacao(String versao, long timestamp) {
                super();
                this.versao = versao;
                this.timestamp = timestamp;
            }

            @Override
            public String toString() {
                return "InicioCompilacao(" + "versao=" + versao + ", " + "timestamp=" + timestamp + ")";
            }

            @Override
            public boolean equals(Object o) {
                if (this == o) return true;
                if (!(o instanceof InicioCompilacao)) return false;
                InicioCompilacao that = (InicioCompilacao) o;
                return Objects.equals(versao, that.versao) && Objects.equals(timestamp, that.timestamp);
            }

            @Override
            public int hashCode() {
                return Objects.hash(versao, timestamp);
            }

            public InicioCompilacao copy(String versao, long timestamp) {
                return new InicioCompilacao(versao, timestamp);
            }

            public String component1() {
                return versao;
            }

            public long component2() {
                return timestamp;
            }

        }

        public static final class ModuloConcluido extends EventoCompilacao {
            public final String nomeModulo;
            public final long duracaoMs;
            public ModuloConcluido(String nomeModulo, long duracaoMs) {
                super();
                this.nomeModulo = nomeModulo;
                this.duracaoMs = duracaoMs;
            }

            @Override
            public String toString() {
                return "ModuloConcluido(" + "nomeModulo=" + nomeModulo + ", " + "duracaoMs=" + duracaoMs + ")";
            }

            @Override
            public boolean equals(Object o) {
                if (this == o) return true;
                if (!(o instanceof ModuloConcluido)) return false;
                ModuloConcluido that = (ModuloConcluido) o;
                return Objects.equals(nomeModulo, that.nomeModulo) && Objects.equals(duracaoMs, that.duracaoMs);
            }

            @Override
            public int hashCode() {
                return Objects.hash(nomeModulo, duracaoMs);
            }

            public ModuloConcluido copy(String nomeModulo, long duracaoMs) {
                return new ModuloConcluido(nomeModulo, duracaoMs);
            }

            public String component1() {
                return nomeModulo;
            }

            public long component2() {
                return duracaoMs;
            }

        }

        public static final class AlertaEmitido extends EventoCompilacao {
            public final String mensagem;
            public final int linha;
            public AlertaEmitido(String mensagem, int linha) {
                super();
                this.mensagem = mensagem;
                this.linha = linha;
            }

            @Override
            public String toString() {
                return "AlertaEmitido(" + "mensagem=" + mensagem + ", " + "linha=" + linha + ")";
            }

            @Override
            public boolean equals(Object o) {
                if (this == o) return true;
                if (!(o instanceof AlertaEmitido)) return false;
                AlertaEmitido that = (AlertaEmitido) o;
                return Objects.equals(mensagem, that.mensagem) && Objects.equals(linha, that.linha);
            }

            @Override
            public int hashCode() {
                return Objects.hash(mensagem, linha);
            }

            public AlertaEmitido copy(String mensagem, int linha) {
                return new AlertaEmitido(mensagem, linha);
            }

            public String component1() {
                return mensagem;
            }

            public int component2() {
                return linha;
            }

        }

        public static final class CompilacaoFinalizada extends EventoCompilacao {
            public final int totalErros;
            public final boolean sucesso;
            public CompilacaoFinalizada(int totalErros, boolean sucesso) {
                super();
                this.totalErros = totalErros;
                this.sucesso = sucesso;
            }

            @Override
            public String toString() {
                return "CompilacaoFinalizada(" + "totalErros=" + totalErros + ", " + "sucesso=" + sucesso + ")";
            }

            @Override
            public boolean equals(Object o) {
                if (this == o) return true;
                if (!(o instanceof CompilacaoFinalizada)) return false;
                CompilacaoFinalizada that = (CompilacaoFinalizada) o;
                return Objects.equals(totalErros, that.totalErros) && Objects.equals(sucesso, that.sucesso);
            }

            @Override
            public int hashCode() {
                return Objects.hash(totalErros, sucesso);
            }

            public CompilacaoFinalizada copy(int totalErros, boolean sucesso) {
                return new CompilacaoFinalizada(totalErros, sucesso);
            }

            public int component1() {
                return totalErros;
            }

            public boolean component2() {
                return sucesso;
            }

        }

    }

    public static final class BarramentoDeEventosCompilador {
        private final List<Kt.Act1<EventoCompilacao>> ouvintes;
        public BarramentoDeEventosCompilador() {
            this.ouvintes = Kt.<Kt.Act1<EventoCompilacao>>mutableListOf();
        }

        public void registrarOuvinte(Kt.Act1<EventoCompilacao> ouvinte) {
            ouvintes.add(ouvinte);
        }

        public void dispararEvento(EventoCompilacao evento) {
            Kt.forEach(ouvintes, (Kt.Act1<EventoCompilacao> ouvinte) -> ouvinte.accept(evento));
        }

    }

    @FunctionalInterface
    public static interface ListenerProgresso {
        public void onProgresso(int porcentagem, String mensagem);

    }

    public static final class MotorTranspilacao {
        public final ListenerProgresso listenerProgresso;
        public MotorTranspilacao(ListenerProgresso listenerProgresso) {
            this.listenerProgresso = listenerProgresso;
        }

        public void executar() {
            listenerProgresso.onProgresso(25, "Carregando arquivos de cabeçalho...");
            listenerProgresso.onProgresso(60, "Otimizando árvores sintáticas...");
            listenerProgresso.onProgresso(100, "Código C gerado com sucesso!");
        }

    }


    public static void main(String[] args) {
        main();
    }
}
