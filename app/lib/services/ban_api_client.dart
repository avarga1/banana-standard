import 'dart:convert';
import 'package:http/http.dart' as http;
import '../constants.dart';

/// Raw HTTP client for the local BAN node API.
/// No state, no side effects — just requests and responses.
class BanApiClient {
  Future<Map<String, dynamic>> get(String endpoint) async {
    final response = await http
        .get(Uri.parse('${BanConstants.apiBaseUrl}$endpoint'))
        .timeout(BanConstants.apiTimeout);

    _assertOk(response);
    return json.decode(response.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> post(
    String endpoint, [
    Map<String, dynamic>? body,
  ]) async {
    final response = await http
        .post(
          Uri.parse('${BanConstants.apiBaseUrl}$endpoint'),
          headers: {'Content-Type': 'application/json'},
          body: body != null ? json.encode(body) : null,
        )
        .timeout(BanConstants.apiPostTimeout);

    _assertOk(response);
    return json.decode(response.body) as Map<String, dynamic>;
  }

  void _assertOk(http.Response response) {
    if (response.statusCode != 200) {
      final body = json.decode(response.body) as Map<String, dynamic>;
      throw BanApiException(
        body['detail']?.toString() ?? 'Unknown error',
        response.statusCode,
      );
    }
  }
}

class BanApiException implements Exception {
  final String message;
  final int statusCode;

  const BanApiException(this.message, this.statusCode);

  @override
  String toString() => 'BanApiException($statusCode): $message';
}
