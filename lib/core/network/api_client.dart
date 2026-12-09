
import 'dart:convert';
import 'dart:io';

import '../config/app_config.dart';

class ApiClient {
  ApiClient({HttpClient? httpClient})
      : _httpClient = httpClient ?? HttpClient();

  final HttpClient _httpClient;

  Future<dynamic> get(String path) async {
    return _send('GET', path);
  }

  Future<dynamic> post(
    String path, {
    Map<String, dynamic>? body,
  }) async {
    return _send('POST', path, body: body);
  }

  Future<dynamic> _send(
    String method,
    String path, {
    Map<String, dynamic>? body,
  }) async {
    final baseUri = Uri.parse(AppConfig.apiBaseUrl);
    final uri = baseUri.resolve(path);

    try {
      final request = await _httpClient.openUrl(method, uri);

      request.headers.contentType = ContentType.json;
      request.headers.set(
        HttpHeaders.acceptHeader,
        'application/json',
      );

      if (body != null) {
        request.write(jsonEncode(body));
      }

      final response = await request.close().timeout(
        const Duration(seconds: 15),
      );

      final responseBody = await response
          .transform(utf8.decoder)
          .join()
          .timeout(const Duration(seconds: 15));

      if (responseBody.isEmpty) {
        if (response.statusCode >= 200 &&
            response.statusCode < 300) {
          return null;
        }
      }

      final data = jsonDecode(responseBody);

      if (response.statusCode < 200 ||
          response.statusCode >= 300) {
        throw ApiException(
          response.statusCode,
          data,
        );
      }

      return data;
    } on SocketException {
      throw const ApiException(
        0,
        'Cannot connect to AegisVault backend.',
      );
    } on FormatException {
      throw const ApiException(
        0,
        'Invalid response received from backend.',
      );
    } on HttpException {
      throw const ApiException(
        0,
        'HTTP communication failed.',
      );
    }
  }

  void close() {
    _httpClient.close();
  }
}

class ApiException implements Exception {
  const ApiException(this.statusCode, this.message);

  final int statusCode;
  final dynamic message;

  @override
  String toString() {
    return 'ApiException($statusCode): $message';
  }
}
