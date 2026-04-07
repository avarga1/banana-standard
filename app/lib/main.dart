import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'constants.dart';
import 'services/ban_service.dart';
import 'screens/home_screen.dart';
import 'src/rust/frb_generated.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await RustLib.init();
  runApp(const BanApp());
}

class BanApp extends StatelessWidget {
  const BanApp({super.key});

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider(
      create: (_) => BanService(),
      child: MaterialApp(
        title: '🍌 BAN',
        debugShowCheckedModeBanner: false,
        theme: ThemeData(
          useMaterial3: true,
          colorScheme: ColorScheme.fromSeed(
            seedColor: BanConstants.bananaYellow,
            brightness: Brightness.dark,
          ),
          scaffoldBackgroundColor: BanConstants.surfaceDark,
          appBarTheme: const AppBarTheme(
            backgroundColor: Colors.transparent,
            elevation: 0,
          ),
          cardTheme: CardThemeData(
            color: BanConstants.cardDark,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(16),
            ),
          ),
        ),
        home: const HomeScreen(),
      ),
    );
  }
}
