// import 'package:flutter/material.dart';
// import 'package:webview_flutter/webview_flutter.dart';
// import 'package:webview_flutter_wkwebview/webview_flutter_wkwebview.dart';

// void main() {
//   runApp(const MyApp());
// }

// class MyApp extends StatefulWidget {
//   const MyApp({super.key});

//   @override
//   State<MyApp> createState() => _MyAppState();
// }

// class _MyAppState extends State<MyApp> {
//   late final WebViewController controller;

//   @override
//   void initState() {
//     super.initState();
//     WebViewPlatform.instance = WebKitWebViewPlatform(); // ✅ 핵심 부분

//     controller = WebViewController()
//       ..setJavaScriptMode(JavaScriptMode.unrestricted)
//       ..loadRequest(Uri.parse('http://127.0.0.1:5001/webview'));
//   }

//   @override
//   Widget build(BuildContext context) {
//     return MaterialApp(
//       home: Scaffold(
//         appBar: AppBar(
//           title: const Text('Audiobook Webview'),
//         ),
//         body: WebViewWidget(controller: controller),
//       ),
//     );
//   }
// }
