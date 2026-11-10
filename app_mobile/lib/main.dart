// App mobile do ICEIBank (Sprint 3).
//
// Organização em MVC, como o frontend web do Sprint 1:
// - Model: lib/data/api.dart (HTTP para as 3 agências) e lib/config/ambiente.dart
// - Controller: lib/state/*.dart (ChangeNotifier, via provider)
// - View: lib/ui/*.dart (widgets)
import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:hive_ce_flutter/hive_flutter.dart';
import 'package:provider/provider.dart';

import 'config/ambiente.dart';
import 'data/api.dart';
import 'data/armazenamento.dart';
import 'state/conectividade.dart';
import 'state/contas.dart';
import 'state/lideranca.dart';
import 'state/sessao.dart';
import 'ui/home_page.dart';
import 'ui/login_page.dart';

/// Com --dart-define=E2E=true a árvore de semântica fica sempre ligada, para o
/// Playwright encontrar os widgets no Flutter web, que desenha tudo num canvas.
const bool modoE2E = bool.fromEnvironment('E2E');

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  if (modoE2E) SemanticsBinding.instance.ensureSemantics();
  await Hive.initFlutter();
  final caixaSessao = await Hive.openBox('sessao');
  final sessao = SessaoNotifier(Api(Ambiente()), caixaSessao);
  runApp(ChangeNotifierProvider.value(value: sessao, child: const IceibankApp()));
}

class IceibankApp extends StatelessWidget {
  const IceibankApp({super.key});

  @override
  Widget build(BuildContext context) {
    final sessao = context.watch<SessaoNotifier>();
    Widget app = MaterialApp(
      title: 'ICEIBank',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(colorSchemeSeed: const Color(0xFF1B5E8C), useMaterial3: true, fontFamily: 'Roboto'),
      home: sessao.logado ? const HomePage() : const LoginPage(),
    );
    if (sessao.logado) {
      // Contas e liderança existem só durante a sessão de UM usuário. Quando a
      // sessão termina (sair ou 401) ou outra pessoa entra, a chave abaixo muda:
      // os controllers são descartados (o polling para) e criados do zero. Assim
      // ninguém vê dados de quem saiu, e a navegação volta para a tela inicial
      // (o login não fica escondido embaixo da tela de uma conta).
      app = MultiProvider(
        providers: [
          ChangeNotifierProvider(
            create: (_) => ContasNotifier(sessao.api, sessao,
                armazenamento: Armazenamento(sessao.usuario!), conectividade: Conectividade()),
          ),
          ChangeNotifierProvider(create: (_) => LiderancaNotifier(sessao.api)),
        ],
        child: app,
      );
    }
    return KeyedSubtree(key: ValueKey(sessao.logado ? 'sessao:${sessao.usuario}' : 'sem-sessao'), child: app);
  }
}
