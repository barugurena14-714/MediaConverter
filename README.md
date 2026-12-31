# Media Converter（Windows 11 / 64bit）

動画・音声をMP4 / MP3 / WAVへ変換するデスクトップアプリです。変換はPC内で行い、元ファイルは変更・削除しません。

## 完成版EXEを作る方法（Pythonのインストール不要）

このプロジェクトにはWindows用の自動ビルド設定を含めています。ビルド処理はGitHubのWindowsサーバー上で行われるため、利用するPCにPythonやFFmpegをインストールする必要はありません。

1. ZIPを展開します。
2. GitHubにサインインし、新しい空のリポジトリを作成します。
3. 展開したフォルダの中身をリポジトリへアップロードして保存します（`.github/workflows/build-windows.yml` も含めます）。
4. リポジトリの **Actions** タブを開き、**Build Windows app** を選択します。
5. **Run workflow** を押してビルドを開始します。
6. 完了した実行ページの **Artifacts** から `MediaConverter-Windows11-x64` をダウンロードし、ZIPを展開します。
7. `MediaConverter.exe` をダブルクリックして起動します。

初回ビルド時はGitHubアカウントが必要です。完成版をダウンロードした後は、通常の変換にネット接続は不要です。

## 機能

- 入力：MP4 / MOV / M4V / MKV / AVI / WMV / FLV / WebM / 3GP / TS / MTS / M2TS / MPG / MPEG / VOB / OGV / ASF / MP3 / WAV / M4A / AAC / FLAC / OGG / OPUS / WMA / AIFF / AMR / CAF など
- 出力：MP4（H.264 + AAC）、MP3（128 / 192 / 256 / 320 kbps）、WAV（16 / 24 bit、44.1 / 48 / 96 kHz）
- 複数ファイル・フォルダの一括追加
- 保存先指定、進捗表示、完了・失敗表示
- 同名ファイルがある場合は別名で保存

## 注意

- DRM保護されたファイルや破損ファイルなどは変換できない場合があります。
- MP4は再エンコードするため、時間がかかることがあります。
- 自動ビルドはFFmpegのWindows essentials buildを取得して同梱します。FFmpegのライセンスおよび配布条件は https://www.gyan.dev/ffmpeg/builds/ とFFmpeg公式情報を確認してください。
- この環境からWindows実機での起動テストは行えていません。初回起動時にWindows Defender SmartScreenの警告が出る場合があります。発行元未確認のアプリに関する一般的な警告であり、実行前に自分で入手元と内容を確認してください。
