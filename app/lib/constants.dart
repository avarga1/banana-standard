import 'package:flutter/material.dart';

class BanConstants {
  // API
  static const String apiHost = '127.0.0.1';
  static const int apiPort = 6969;
  static String get apiBaseUrl => 'http://$apiHost:$apiPort';

  // Colors
  static const Color bananaYellow = Color(0xFFFFE135);
  static const Color bananaAmber = Color(0xFFFFB800);
  static const Color surfaceDark = Color(0xFF1A1A1A);
  static const Color cardDark = Color(0xFF2A2A2A);

  // Mining difficulty levels
  static const List<MiningDifficulty> difficulties = [
    MiningDifficulty(label: 'Easy', value: 2, reward: 0.10),
    MiningDifficulty(label: 'Medium', value: 3, reward: 0.15),
    MiningDifficulty(label: 'Hard', value: 4, reward: 0.225),
  ];

  // History page size
  static const int historyLimit = 20;

  // Poll interval while mining
  static const Duration miningPollInterval = Duration(seconds: 2);

  // API timeout
  static const Duration apiTimeout = Duration(seconds: 5);
  static const Duration apiPostTimeout = Duration(seconds: 30);
}

class MiningDifficulty {
  final String label;
  final int value;
  final double reward;

  const MiningDifficulty({
    required this.label,
    required this.value,
    required this.reward,
  });
}
