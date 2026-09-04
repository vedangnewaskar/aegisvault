import 'package:flutter/material.dart';

final appTheme = ThemeData(
  useMaterial3: true,
  brightness: Brightness.dark,

  scaffoldBackgroundColor: const Color(0xFF0B0F0E),

  colorScheme: const ColorScheme.dark(
    primary: Color(0xFF35D07F),
    secondary: Color(0xFF5EE6A8),
    surface: Color(0xFF121816),
    onSurface: Color(0xFFF2F5F3),
  ),

  appBarTheme: const AppBarTheme(
    backgroundColor: Color(0xFF0B0F0E),
    foregroundColor: Color(0xFFF2F5F3),
    elevation: 0,
  ),

  cardTheme: const CardThemeData(
    color: Color(0xFF121816),
    elevation: 0,
    margin: EdgeInsets.zero,
  ),

  textTheme: const TextTheme(
    headlineLarge: TextStyle(
      fontSize: 32,
      fontWeight: FontWeight.bold,
    ),
    headlineMedium: TextStyle(
      fontSize: 26,
      fontWeight: FontWeight.bold,
    ),
    titleLarge: TextStyle(
      fontSize: 20,
      fontWeight: FontWeight.w600,
    ),
    bodyLarge: TextStyle(
      fontSize: 16,
    ),
    bodyMedium: TextStyle(
      fontSize: 14,
      color: Color(0xFF9AA7A1),
    ),
  ),
);