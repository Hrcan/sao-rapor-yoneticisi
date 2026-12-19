; Inno Setup 6 - Türkçe kurulum sihirbazı. Derleme: build_exe.bat
#ifndef Surum
  #define Surum "0.0.0"
#endif

[Setup]
AppId={{6F1B7C52-5A0E-4B7E-9C0A-5A0E0A0B7701}
AppName=SAO Rapor Yöneticisi
AppVersion={#Surum}
AppPublisher=Hrcan
DefaultDirName={autopf}\SAO Rapor Yöneticisi
DefaultGroupName=SAO Rapor Yöneticisi
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=kurulum
OutputBaseFilename=SAO_Rapor_Yoneticisi_Kurulum_v{#Surum}
SetupIconFile=assets\logo.ico
UninstallDisplayIcon={app}\SAO_Rapor_Yoneticisi.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
InfoBeforeFile=kurulum_bilgi.txt

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "masaustu"; Description: "Masaüstü kısayolu oluştur"; GroupDescription: "Ek görevler:"

[Files]
Source: "dist\SAO_Rapor_Yoneticisi\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\SAO Rapor Yöneticisi"; Filename: "{app}\SAO_Rapor_Yoneticisi.exe"
Name: "{group}\SAO Rapor Yöneticisi'ni Kaldır"; Filename: "{uninstallexe}"
Name: "{autodesktop}\SAO Rapor Yöneticisi"; Filename: "{app}\SAO_Rapor_Yoneticisi.exe"; Tasks: masaustu

[Run]
Filename: "{app}\SAO_Rapor_Yoneticisi.exe"; Description: "SAO Rapor Yöneticisi'ni başlat"; Flags: nowait postinstall skipifsilent

[Code]
// Kaldırırken verilerin silinip silinmeyeceği sorulur (varsayılan: korunur).
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Veri: String;
  Sonuc: Integer;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    Veri := ExpandConstant('{localappdata}\SAO_Rapor_Yoneticisi');
    if DirExists(Veri) then
    begin
      Sonuc := MsgBox('Raporlarınız, veritabanlarınız ve yedekleriniz de silinsin mi?' + #13#10 + Veri + #13#10#13#10 + 'Hayır derseniz verileriniz korunur.', mbConfirmation, MB_YESNO or MB_DEFBUTTON2);
      if Sonuc = IDYES then DelTree(Veri, True, True, True);
    end;
  end;
end;
