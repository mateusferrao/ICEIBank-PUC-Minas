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
  final api = Api(Ambiente());
  final sessao = SessaoNotifier(api, caixaSessao);
  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider.value(value: sessao),
        ChangeNotifierProvider(create: (_) => ContasNotifier(api, sessao)),
        ChangeNotifierProvider(create: (_) => LiderancaNotifier(api)),
      ],
      child: const IceibankApp(),
    ),
  );
}

class IceibankApp extends StatefulWidget {
  const IceibankApp({super.key});

  @override
  State<IceibankApp> createState() => _IceibankAppState();
}

class _IceibankAppState extends State<IceibankApp> {
  final _navegador = GlobalKey<NavigatorState>();
  late final SessaoNotifier _sessao;
  bool _estavaLogado = false;

  @override
  void initState() {
    super.initState();
    _sessao = context.read<SessaoNotifier>();
    _estavaLogado = _sessao.logado;
    _sessao.addListener(_aoMudarSessao);
  }

  /// Sessão expirou (401) ou a pessoa saiu: fecha as telas abertas por cima
  /// (por exemplo, a de uma conta), senão o login ficaria escondido embaixo delas.
  void _aoMudarSessao() {
    if (_estavaLogado && !_sessao.logado) {
      _navegador.currentState?.popUntil((rota) => rota.isFirst);
    }
    _estavaLogado = _sessao.logado;
  }

  @override
  void dispose() {
    _sessao.removeListener(_aoMudarSessao);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final sessao = context.watch<SessaoNotifier>();
    return MaterialApp(
      navigatorKey: _navegador,
      title: 'ICEIBank',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(colorSchemeSeed: const Color(0xFF1B5E8C), useMaterial3: true, fontFamily: 'Roboto'),
      // A chave muda com o usuário: ao trocar de conta, a home recomeça do zero.
      home: sessao.logado ? HomePage(key: ValueKey(sessao.usuario)) : const LoginPage(),
    );
  }
}
