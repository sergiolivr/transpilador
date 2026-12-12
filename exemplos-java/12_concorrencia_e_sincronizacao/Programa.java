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
        System.out.println("      CONCORRÊNCIA, SINCRONIZAÇÃO E CONTROLE      ");
        System.out.println("==================================================\n");
        System.out.println(">>> 1. ESTADO COMPARTILHADO COM OPERAÇÕES ATÔMICAS:");
        final AtomicInteger contadorInstrucoes = new AtomicInteger(0);
        final List<Thread> threads = Kt.<Thread>mutableListOf();
        for (int i = 1; i <= 5; i++) {
            {
                final Thread t = Kt.thread(true, ("Worker-" + String.valueOf(i)), () -> {
                    for (int j = 1; j <= 100; j++) {
                        {
                            contadorInstrucoes.incrementAndGet();
                        }
                    }
                });
                threads.add(t);
            }
        }
        Kt.forEach(threads, (it) -> Kt.join(it));
        System.out.println(("  Total de instruções contadas atomicamente (esperado 500): " + String.valueOf(contadorInstrucoes.get()) + "\n"));
        System.out.println(">>> 2. EXCLUSÃO MÚTUA COM MUTEX / REENTRANTLOCK:");
        final ReentrantLock travaExclusao = new ReentrantLock();
        final List<String> registroErrosCompartilhado = Kt.<String>mutableListOf();
        final List<Thread> threadsLock = Kt.map(Kt.toList(Kt.range(1, 3, true)), (Integer workerId) -> Kt.thread(true, () -> Kt.withLockValue(travaExclusao, () -> registroErrosCompartilhado.add(("Alerta registrado com segurança pelo Worker-" + String.valueOf(workerId) + ".")))));
        Kt.forEach(threadsLock, (it) -> Kt.join(it));
        Kt.forEach(registroErrosCompartilhado, (it) -> System.out.println(("    " + String.valueOf(it))));
        System.out.println();
        System.out.println(">>> 3. COMUNICAÇÃO BASEADA EM MENSAGENS (CANAIS / PRODUTOR-CONSUMIDOR):");
        final LinkedBlockingQueue<MensagemCompilacao> canalCompilacao = new LinkedBlockingQueue<MensagemCompilacao>();
        final List<String> arquivosFonte = Kt.<String>listOf("Lexer.kt", "Parser.kt", "AstNode.kt", "CodeGen.kt");
        final Thread threadProdutora = Kt.thread(true, "Produtor-Scanner", () -> {
            for (String arq : arquivosFonte) {
                {
                    Kt.sleep(30);
                    final MensagemCompilacao msg = new MensagemCompilacao(arq, Kt.random(Kt.toList(Kt.range(50, 200, true))));
                    Kt.putQueue(canalCompilacao, msg);
                    System.out.println(("  [Produtor] Enviou: " + String.valueOf(arq) + " (" + String.valueOf(msg.linhasCompiladas) + " linhas)"));
                }
            }
        });
        final Thread threadConsumidora = Kt.thread(true, "Consumidor-Emissor", () -> {
            final int[] processados = {0};
            while ((processados[0] < arquivosFonte.size())) {
                {
                    final MensagemCompilacao msg = Kt.pollQueue(canalCompilacao, 500, TimeUnit.MILLISECONDS);
                    if (!Kt.eq(msg, null)) {
                        {
                            System.out.println(("    [Consumidor] Recebeu e transpilou: " + String.valueOf(msg.nomeArquivo)));
                            processados[0]++;
                        }
                    }
                }
            }
        });
        Kt.join(threadProdutora);
        Kt.join(threadConsumidora);
        System.out.println("\n==================================================");
        System.out.println("Conclusão: Seja através de Atomics, Locks ou Canais,");
        System.out.println("Kotlin oferece ferramentas robustas para evitar condições de corrida.");
        System.out.println("==================================================");
    }

    public static final class MensagemCompilacao {
        public final String nomeArquivo;
        public final int linhasCompiladas;
        public MensagemCompilacao(String nomeArquivo, int linhasCompiladas) {
            this.nomeArquivo = nomeArquivo;
            this.linhasCompiladas = linhasCompiladas;
        }

        @Override
        public String toString() {
            return "MensagemCompilacao(" + "nomeArquivo=" + nomeArquivo + ", " + "linhasCompiladas=" + linhasCompiladas + ")";
        }

        @Override
        public boolean equals(Object o) {
            if (this == o) return true;
            if (!(o instanceof MensagemCompilacao)) return false;
            MensagemCompilacao that = (MensagemCompilacao) o;
            return Objects.equals(nomeArquivo, that.nomeArquivo) && Objects.equals(linhasCompiladas, that.linhasCompiladas);
        }

        @Override
        public int hashCode() {
            return Objects.hash(nomeArquivo, linhasCompiladas);
        }

        public MensagemCompilacao copy(String nomeArquivo, int linhasCompiladas) {
            return new MensagemCompilacao(nomeArquivo, linhasCompiladas);
        }

        public String component1() {
            return nomeArquivo;
        }

        public int component2() {
            return linhasCompiladas;
        }

    }


    public static void main(String[] args) {
        main();
    }
}
