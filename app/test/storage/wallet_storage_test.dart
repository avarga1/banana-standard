import 'package:ban_app/models/ban_transaction.dart';
import 'package:ban_app/storage/wallet_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() {
    SharedPreferences.setMockInitialValues({});
  });

  test('addTransaction deduplicates history and transfer count', () async {
    await WalletStorage.save(
      address: 'wallet-1',
      privateKeyHex: 'private-key',
      publicKeyHex: 'public-key',
    );

    const tx = BanTransaction(
      id: 'tx-1',
      type: TransactionType.received,
      amount: 1.25,
      timestamp: 123.0,
      counterparty: 'peer-1',
      memo: 'bananas',
    );

    await WalletStorage.addTransaction(tx);
    await WalletStorage.addTransaction(tx);

    final history = await WalletStorage.loadHistory();
    final wallet = await WalletStorage.load();
    final exists = await WalletStorage.hasTransaction('tx-1');

    expect(history, hasLength(1));
    expect(history.single.id, 'tx-1');
    expect(exists, isTrue);
    expect(wallet, isNotNull);
    expect(wallet!['transfer_count'], 1);
  });
}
