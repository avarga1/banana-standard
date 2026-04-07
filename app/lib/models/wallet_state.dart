class WalletState {
  final double balance;
  final String address;
  final double totalMined;
  final int transferCount;

  const WalletState({
    required this.balance,
    required this.address,
    required this.totalMined,
    required this.transferCount,
  });

  factory WalletState.empty() => const WalletState(
        balance: 0,
        address: '',
        totalMined: 0,
        transferCount: 0,
      );

  factory WalletState.fromMap(Map<String, dynamic> map) {
    final stats = map['stats'] as Map<String, dynamic>? ?? {};
    return WalletState(
      balance: (map['balance'] as num).toDouble(),
      address: map['address'] as String? ?? '',
      totalMined: (stats['total_mined'] as num?)?.toDouble() ?? 0,
      transferCount: (stats['transfer_count'] as num?)?.toInt() ?? 0,
    );
  }
}

class MiningStats {
  final bool isMining;
  final int hashRate;
  final int totalHashes;
  final int difficulty;

  const MiningStats({
    required this.isMining,
    required this.hashRate,
    required this.totalHashes,
    required this.difficulty,
  });

  factory MiningStats.idle() => const MiningStats(
        isMining: false,
        hashRate: 0,
        totalHashes: 0,
        difficulty: 2,
      );

  factory MiningStats.fromMap(Map<String, dynamic> map) => MiningStats(
        isMining: map['is_mining'] as bool? ?? false,
        hashRate: (map['hash_rate'] as num?)?.toInt() ?? 0,
        totalHashes: (map['total_hashes'] as num?)?.toInt() ?? 0,
        difficulty: (map['difficulty'] as num?)?.toInt() ?? 2,
      );
}
