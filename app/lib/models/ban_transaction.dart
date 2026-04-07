enum TransactionType { mine, received, sent, unknown }

class BanTransaction {
  final String id;
  final TransactionType type;
  final double amount;
  final double timestamp;
  final String? counterparty;
  final String? memo;

  const BanTransaction({
    required this.id,
    required this.type,
    required this.amount,
    required this.timestamp,
    this.counterparty,
    this.memo,
  });

  factory BanTransaction.fromMap(Map<String, dynamic> map) {
    final rawType = map['type'] as String? ?? '';
    final direction = map['direction'] as String?;

    TransactionType type;
    if (rawType == 'mine') {
      type = TransactionType.mine;
    } else if (rawType == 'transfer' && direction == 'in') {
      type = TransactionType.received;
    } else if (rawType == 'transfer' && direction == 'out') {
      type = TransactionType.sent;
    } else {
      type = TransactionType.unknown;
    }

    return BanTransaction(
      id: map['id']?.toString() ?? '',
      type: type,
      amount: (map['amount'] as num).toDouble(),
      timestamp: (map['timestamp'] as num).toDouble(),
      counterparty: map['counterparty'] as String?,
      memo: map['memo'] as String?,
    );
  }

  bool get isCredit =>
      type == TransactionType.mine || type == TransactionType.received;

  DateTime get dateTime =>
      DateTime.fromMillisecondsSinceEpoch((timestamp * 1000).toInt());

  String get relativeTime {
    final diff = DateTime.now().difference(dateTime);
    if (diff.inMinutes < 1) return 'Just now';
    if (diff.inMinutes < 60) return '${diff.inMinutes}m ago';
    if (diff.inHours < 24) return '${diff.inHours}h ago';
    return '${diff.inDays}d ago';
  }
}
