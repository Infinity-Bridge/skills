#!/usr/bin/env python3
"""Build, metadata-patch, officially sign (VerifyAssembly), and deterministically package a CF 3.5 SIMPL# .clz."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape as xml_escape
import zipfile
import zlib
from pathlib import Path
from typing import Dict, List

EXPECTED_SIGNER = "258CCE9B7DA79C8D5C33431BDA2DD32CB64AEC7D"

SIGNER_CS = r"""using System;
using System.IO;
using System.Reflection;
using System.Security.Cryptography.X509Certificates;
using Mono.Cecil;

internal static class Signer
{
    private const string SandboxHash = "FEF3EC6A8B41FAAE853038E36BD694970F6ADD26D01D59DE338CC2EEC2B3A0E6D5C281F1DA99CDD72FDC9D4A9D51F538";
    private const string CrestronSignerThumbprint = "258CCE9B7DA79C8D5C33431BDA2DD32CB64AEC7D";

    private static int Main(string[] args)
    {
        try
        {
            if (args.Length == 5 && string.Equals(args[0], "patch", StringComparison.OrdinalIgnoreCase))
            {
                Patch(args[1], args[2], args[3], args[4]);
                Console.WriteLine("metadata=patched");
                return 0;
            }
            if (args.Length == 8 && string.Equals(args[0], "sign", StringComparison.OrdinalIgnoreCase))
            {
                Sign(args[1], args[2], args[3], args[4], args[5], args[6], args[7]);
                return 0;
            }
            return 2;
        }
        catch (Exception ex)
        {
            Exception current = ex;
            while (current.InnerException != null) current = current.InnerException;
            Console.Error.WriteLine(current.GetType().FullName + ": " + current.Message);
            return 1;
        }
    }

    private static void RegisterResolver(string compilerPath, string servicesPath, string ionicPath, string cecilPath)
    {
        string[] paths = new[] { compilerPath, servicesPath, ionicPath, cecilPath };
        AppDomain.CurrentDomain.AssemblyResolve += delegate(object sender, ResolveEventArgs eventArgs)
        {
            AssemblyName requested = new AssemblyName(eventArgs.Name);
            for (int index = 0; index < paths.Length; index++)
            {
                string candidate = paths[index];
                if (candidate == null || !File.Exists(candidate)) continue;
                if (string.Equals(Path.GetFileNameWithoutExtension(candidate), requested.Name, StringComparison.OrdinalIgnoreCase))
                    return Assembly.LoadFrom(candidate);
            }
            return null;
        };
    }

    private static void Patch(string assemblyPath, string cecilPath, string customAttributesPath, string mvidText)
    {
        RegisterResolver(null, null, null, cecilPath);
        Assembly cecilAssembly = typeof(AssemblyDefinition).Assembly;
        MethodInfo readAssembly = cecilAssembly.GetType("Mono.Cecil.AssemblyDefinition", true).GetMethod("ReadAssembly", new[] { typeof(string) });
        AssemblyDefinition definition = (AssemblyDefinition)readAssembly.Invoke(null, new object[] { Path.GetFullPath(assemblyPath) });
        AssemblyDefinition sdk = (AssemblyDefinition)readAssembly.Invoke(null, new object[] { Path.GetFullPath(customAttributesPath) });
        TypeDefinition attributeType = sdk.MainModule.GetType("Crestron.SandboxCustomAttributes.AssemblyInfoAttribute");
        if (attributeType == null) throw new InvalidOperationException("Sandbox AssemblyInfoAttribute not found");

        MethodDefinition constructor = null;
        for (int index = 0; index < attributeType.Methods.Count; index++)
        {
            MethodDefinition candidate = attributeType.Methods[index];
            if (candidate.Name == ".ctor" && candidate.Parameters.Count == 1) { constructor = candidate; break; }
        }
        if (constructor == null) throw new InvalidOperationException("Sandbox AssemblyInfoAttribute(string) not found");

        for (int index = definition.CustomAttributes.Count - 1; index >= 0; index--)
        {
            if (definition.CustomAttributes[index].AttributeType.FullName == "Crestron.SandboxCustomAttributes.AssemblyInfoAttribute")
                definition.CustomAttributes.RemoveAt(index);
        }
        CustomAttribute customAttribute = new CustomAttribute(definition.MainModule.Import(constructor));
        customAttribute.ConstructorArguments.Add(new CustomAttributeArgument(definition.MainModule.TypeSystem.String, SandboxHash));
        definition.CustomAttributes.Add(customAttribute);

        AssemblyNameReference desktopMscorlib = null;
        for (int index = 0; index < definition.MainModule.AssemblyReferences.Count; index++)
        {
            AssemblyNameReference reference = definition.MainModule.AssemblyReferences[index];
            if (reference.Name == "mscorlib" && reference.Version == new Version(2, 0, 0, 0)) { desktopMscorlib = reference; break; }
        }
        if (desktopMscorlib == null)
        {
            desktopMscorlib = new AssemblyNameReference("mscorlib", new Version(2, 0, 0, 0));
            desktopMscorlib.PublicKeyToken = new byte[] { 0xb7, 0x7a, 0x5c, 0x56, 0x19, 0x34, 0xe0, 0x89 };
            definition.MainModule.AssemblyReferences.Add(desktopMscorlib);
        }
        desktopMscorlib.Culture = string.Empty;
        Guid mvid = new Guid(mvidText);
        definition.MainModule.Mvid = mvid;
        string implName = "<PrivateImplementationDetails>{" + mvid.ToString("D").ToUpperInvariant() + "}";
        for (int index = 0; index < definition.MainModule.Types.Count; index++)
        {
            TypeDefinition type = definition.MainModule.Types[index];
            if (type.Name.StartsWith("<PrivateImplementationDetails>", StringComparison.Ordinal)) type.Name = implName;
        }
        string normalizedPath = Path.GetFullPath(assemblyPath);
        definition.Write(normalizedPath);
        byte[] image = File.ReadAllBytes(normalizedPath);
        int peOffset = BitConverter.ToInt32(image, 0x3c);
        image[peOffset + 8] = 0; image[peOffset + 9] = 0; image[peOffset + 10] = 0; image[peOffset + 11] = 0;
        File.WriteAllBytes(normalizedPath, image);
    }

    private static void Sign(string assemblyPath, string compilerPath, string servicesPath, string ionicPath, string workDirectory, string cresdbPath, string expectedThumbprint)
    {
        RegisterResolver(compilerPath, servicesPath, ionicPath, null);
        Assembly.LoadFrom(servicesPath);
        Type helperType = Assembly.LoadFrom(compilerPath).GetType("CSharpCompiler.CLZManagementHelper", true);
        object helper = helperType.GetConstructor(new[] { typeof(string), typeof(string), typeof(bool), typeof(bool), typeof(bool) })
            .Invoke(new object[] { Path.GetFullPath(workDirectory), Path.GetFullPath(cresdbPath), false, false, false });
        object service = helperType.GetField("_simplSharpService", BindingFlags.Instance | BindingFlags.NonPublic).GetValue(helper);
        bool verified = (bool)service.GetType().GetMethod("VerifyAssembly", new[] { typeof(string) }).Invoke(service, new object[] { Path.GetFullPath(assemblyPath) });
        if (!verified)
        {
            Console.Error.WriteLine("VerifyAssembly lastWin32Error=" + System.Runtime.InteropServices.Marshal.GetLastWin32Error());
            try
            {
                MethodInfo validate = service.GetType().GetMethod("ValidateAssembly");
                if (validate == null) Console.Error.WriteLine("ValidateAssembly diagnostic unavailable");
                else
                {
                    object validation = validate.Invoke(service, new object[] { Path.GetFullPath(assemblyPath), new System.Collections.Generic.List<string>(), false });
                    foreach (PropertyInfo prop in validation.GetType().GetProperties())
                    {
                        object val = prop.GetValue(validation, null);
                        System.Collections.IEnumerable seq = val as System.Collections.IEnumerable;
                        if (seq != null && !(val is string)) foreach (object item in seq) Console.Error.WriteLine(prop.Name + "=" + item);
                        else Console.Error.WriteLine(prop.Name + "=" + val);
                    }
                }
            }
            catch (Exception diagnosticError)
            {
                Console.Error.WriteLine("ValidateAssembly diagnostic failed: " + diagnosticError.Message);
            }
            throw new InvalidOperationException("SIMPLSharpService.VerifyAssembly returned false");
        }
        X509Certificate cert = X509Certificate.CreateFromSignedFile(Path.GetFullPath(assemblyPath));
        string thumbprint = BitConverter.ToString(cert.GetCertHash()).Replace("-", string.Empty).ToUpperInvariant();
        if (!string.Equals(thumbprint, expectedThumbprint.ToUpperInvariant(), StringComparison.Ordinal) ||
            !string.Equals(thumbprint, CrestronSignerThumbprint, StringComparison.Ordinal))
            throw new InvalidOperationException("Unexpected Crestron signer thumbprint: " + thumbprint);
        Console.WriteLine("signatureThumbprint=" + thumbprint);
    }
}
"""


def md5_hex(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def sha256_hex(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def deterministic_gzip(raw: bytes) -> bytes:
    c = zlib.compressobj(level=9, method=zlib.DEFLATED, wbits=-15)
    body = c.compress(raw) + c.flush()
    return b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x02\xff" + body + struct.pack("<II", zlib.crc32(raw) & 0xFFFFFFFF, len(raw) & 0xFFFFFFFF)


def read_csproj_meta(csproj: Path) -> Dict[str, str]:
    root = ET.parse(csproj).getroot()
    ns = {"m": root.tag.split("}")[0].strip("{")} if root.tag.startswith("{") else {}
    def get(tag: str, default: str = "") -> str:
        el = root.find(f".//m:{tag}", ns) if ns else root.find(f".//{tag}")
        return el.text.strip() if el is not None and el.text else default
    name = get("AssemblyName", csproj.stem)
    ver = get("Version") or get("AssemblyVersion") or "1.0.0.0"
    uses_reflection = "SimplSharpReflectionInterface" in csproj.read_text(encoding="utf-8", errors="replace")
    uses_newtonsoft = "SimplSharpNewtonsoft" in csproj.read_text(encoding="utf-8", errors="replace")
    return {"assemblyName": name, "version": ver, "usesReflection": "1" if uses_reflection else "", "usesNewtonsoft": "1" if uses_newtonsoft else ""}


def stable_mvid(csproj: Path, deps: List[Path]) -> str:
    h = hashlib.sha256()
    proj_dir = csproj.parent
    files = sorted(
        p for p in proj_dir.rglob("*.cs")
        if not {"bin", "obj"}.intersection(x.lower() for x in p.parts)
    ) + [csproj]
    for p in files:
        h.update(str(p.relative_to(proj_dir)).replace("\\", "/").encode("utf-8"))
        h.update(b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
    for d in deps:
        h.update(d.name.encode("utf-8"))
        h.update(b"\0")
        h.update(d.read_bytes())
        h.update(b"\0")
    return str(uuid.UUID(bytes=h.digest()[:16]))


def run_step(cmd: List[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"command failed ({proc.returncode}): {' '.join(cmd)}\n{proc.stdout}\n{proc.stderr}")
    return proc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csproj", required=True, type=Path)
    parser.add_argument("--configuration", choices=("Debug", "Release"), default="Debug")
    parser.add_argument("--out", type=Path, help="Output directory for .clz and signed .dll (defaults to <projDir>/dist)")
    parser.add_argument("--version", help="Override manifest version")
    parser.add_argument("--min-firmware", default="1.007.0017")
    parser.add_argument("--crypto-dll", type=Path, help="Optional explicit SimplSharpCryptographyInterface.dll")
    parser.add_argument("--add-reflection", action="store_true", help="Bundle SimplSharpReflectionInterface.dll")
    parser.add_argument("--add-newtonsoft", action="store_true", help="Bundle SimplSharpNewtonsoft.dll (JSON support)")
    args = parser.parse_args()

    csproj = args.csproj.resolve()
    if not csproj.is_file():
        print(json.dumps({"ok": False, "error": f"csproj not found: {csproj}"}), file=sys.stderr)
        return 2

    pf86 = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
    pf = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    windir = Path(os.environ.get("WINDIR", r"C:\Windows"))
    simpl = pf86 / "Crestron" / "Simpl"
    cresdb = pf86 / "Crestron" / "Cresdb" / "Programming"
    req_refs = cresdb / "Libraries" / "Required References"
    data_dir = cresdb / "Libraries" / "Required Project Files"
    cf = pf86 / "Microsoft.NET" / "SDK" / "CompactFramework" / "v3.5" / "WindowsCE"
    csc35 = windir / "Microsoft.NET" / "Framework" / "v3.5"
    csc40 = windir / "Microsoft.NET" / "Framework" / "v4.0.30319" / "csc.exe"
    msbuild = next(
        (p for p in (
            pf / "Microsoft Visual Studio" / "2022" / "Enterprise" / "MSBuild" / "Current" / "Bin" / "MSBuild.exe",
            pf / "Microsoft Visual Studio" / "2022" / "Professional" / "MSBuild" / "Current" / "Bin" / "MSBuild.exe",
            pf / "Microsoft Visual Studio" / "2022" / "Community" / "MSBuild" / "Current" / "Bin" / "MSBuild.exe",
            pf / "Microsoft Visual Studio" / "2022" / "BuildTools" / "MSBuild" / "Current" / "Bin" / "MSBuild.exe",
            pf86 / "Microsoft Visual Studio" / "2022" / "Enterprise" / "MSBuild" / "Current" / "Bin" / "MSBuild.exe",
            pf86 / "Microsoft Visual Studio" / "2022" / "Professional" / "MSBuild" / "Current" / "Bin" / "MSBuild.exe",
            pf86 / "Microsoft Visual Studio" / "2022" / "Community" / "MSBuild" / "Current" / "Bin" / "MSBuild.exe",
            pf86 / "Microsoft Visual Studio" / "2022" / "BuildTools" / "MSBuild" / "Current" / "Bin" / "MSBuild.exe",
        ) if p.is_file()),
        None,
    )
    if msbuild is None:
        print(json.dumps({"ok": False, "error": "VS2022 MSBuild.exe not found"}), file=sys.stderr)
        return 1

    meta = read_csproj_meta(csproj)
    asm_name = meta["assemblyName"]
    if not asm_name or ".." in asm_name or "/" in asm_name or "\\" in asm_name or ":" in asm_name or os.sep in asm_name or (os.altsep and os.altsep in asm_name):
        print(json.dumps({"ok": False, "error": f"unsafe_assembly_name: {asm_name}"}), file=sys.stderr)
        return 2
    version = args.version or meta["version"]
    out_dir = (args.out or (csproj.parent / "dist")).resolve()

    crypto_dll = (args.crypto_dll or (cresdb / "Libraries" / "SimplSharpCryptographyInterface.dll")).resolve()
    work_dir: Path | None = None
    deps = [
        req_refs / "SimplSharpCustomAttributesInterface.dll",
        req_refs / "SimplSharpHelperInterface.dll",
        crypto_dll,
    ]
    if args.add_reflection or meta["usesReflection"]:
        deps.append(cresdb / "Libraries" / "SimplSharpReflectionInterface.dll")
    if args.add_newtonsoft or meta["usesNewtonsoft"]:
        deps.append(cresdb / "Libraries" / "SimplSharpNewtonsoft.dll")
    resources = [data_dir / "SimplSharpData.dat", data_dir / "SimplSharpData.dat.der"]
    for req in deps + resources:
        if not req.is_file():
            raise FileNotFoundError(f"missing SDK input: {req}")

    try:
        work_dir = Path(tempfile.mkdtemp(prefix="clz-build-"))
        bin_dir = work_dir / "bin"
        obj_dir = work_dir / "obj"
        tools_dir = work_dir / "tools"
        stage = work_dir / "stage"
        for d in (bin_dir, obj_dir, tools_dir, stage):
            d.mkdir(parents=True, exist_ok=True)
        run_step([
            str(msbuild), str(csproj), "/tv:3.5", "/t:Rebuild",
            f"/p:Configuration={args.configuration}", "/p:Platform=AnyCPU",
            f"/p:OutputPath={bin_dir}\\",
            f"/p:BaseIntermediateOutputPath={obj_dir}\\",
            f"/p:IntermediateOutputPath={obj_dir}\\",
            f"/p:FrameworkPathOverride={cf}",
            f"/p:CompactFrameworkPath={cf}",
            f"/p:CscToolPath={csc35}", "/p:CscToolExe=csc.exe",
            f"/p:CrestronProgrammingPath={cresdb}",
            f"/p:CrestronReferencePath={req_refs}",
            f"/p:CrestronCryptographyReference={crypto_dll}",
            "/v:m", "/nologo",
        ], cwd=csproj.parent)

        main_dll = bin_dir / f"{asm_name}.dll"
        if not main_dll.is_file():
            raise RuntimeError(f"MSBuild output missing: {main_dll}")

        signer_cs = tools_dir / "Signer.cs"
        signer_exe = tools_dir / "Signer.exe"
        cecil = simpl / "Mono.Cecil.dll"
        signer_cs.write_text(SIGNER_CS, encoding="utf-8")
        run_step([
            str(csc40), "/nologo", "/noconfig", "/target:exe", "/platform:x86",
            f"/out:{signer_exe}", f"/r:{csc40.parent / 'System.dll'}", f"/r:{cecil}",
            str(signer_cs),
        ], cwd=tools_dir)
        shutil.copy2(cecil, tools_dir / cecil.name)

        mvid = stable_mvid(csproj, deps)
        run_step([str(signer_exe), "patch", str(main_dll), str(cecil), str(req_refs / "SimplSharpCustomAttributesInterface.dll"), mvid], cwd=tools_dir)
        run_step([
            str(signer_exe), "sign", str(main_dll),
            str(simpl / "CSharpCompiler.dll"),
            str(simpl / "Crestron.Tools.SIMPLSharp.Services.dll"),
            str(simpl / "Ionic.Zip.dll"),
            str(bin_dir), str(cresdb), EXPECTED_SIGNER,
        ], cwd=tools_dir)

        shutil.copy2(main_dll, stage / main_dll.name)
        for item in deps + resources:
            shutil.copy2(item, stage / item.name)

        asm_xml = xml_escape(asm_name)
        fw_xml = xml_escape(args.min_firmware)
        cfg = f"""<ProgramInfo>
  <RequiredInfo>
    <FriendlyName>{asm_xml}</FriendlyName>
    <SystemName>{asm_xml}</SystemName>
    <EntryPoint>{asm_xml}</EntryPoint>
    <MinFirmwareVersion>{fw_xml}</MinFirmwareVersion>
    <ProgramTool>SIMPL# Plugin</ProgramTool>
    <DesignToolId>5</DesignToolId>
    <ProgramToolId>5</ProgramToolId>
    <ArchiveName />
  </RequiredInfo>
  <OptionalInfo>
    <ProgrammerName>Crestron SIMPL#</ProgrammerName>
    <CompiledOn>01-01-2026 00:00:00</CompiledOn>
    <CompilerRev>1.0.0.0</CompilerRev>
  </OptionalInfo>
  <Plugin>
    <Version>Crestron.SIMPLSharp, Version=2.0.52.0, Culture=neutral, PublicKeyToken=812d080f93e2de10</Version>
    <Include4.dat />
  </Plugin>
</ProgramInfo>
"""
        (stage / f"{asm_name}.config").write_bytes(cfg.replace("\n", "\r\n").encode("utf-8"))

        staged_main = stage / main_dll.name
        info_lines = [
            f"MainAssembly={staged_main.name}:{md5_hex(staged_main)}",
            f"MainAssemblyMinFirmwareVersion={args.min_firmware}",
        ]
        for r in resources:
            info_lines.append(f"MainAssemblyResource={r.name}:{md5_hex(stage / r.name)}")
        for d in deps:
            dg = md5_hex(stage / d.name)
            info_lines.extend([
                "ü",
                f"DependencySource={d.name}:{dg}",
                f"DependencyPath={asm_name}.clz:{d.name}",
                f"DependencyMainAssembly={d.name}:{dg}",
            ])
        (stage / "manifest.info").write_bytes(("\r\n".join(info_lines) + "\r\n").encode("utf-8-sig"))

        nid = 3
        dep_items = []
        for d in deps:
            dg = md5_hex(stage / d.name)
            dep_items.append({
                "$id": str(nid), "Filename": d.name, "Hash": dg, "Source": d.name, "SourceHash": dg,
                "Path": f"{asm_name}.clz:{d.name}", "LocalPath": "", "Dependencies": [], "Resources": [],
            })
            nid += 1
        res_items = []
        for r in resources:
            res_items.append({
                "$id": str(nid), "Filename": r.name, "Hash": md5_hex(stage / r.name),
                "Source": f"{asm_name}.clz", "Path": f"{asm_name}.clz", "LocalPath": r.name,
            })
            nid += 1
        model = {
            "$id": "1", "Name": f"{asm_name}.clz",
            "MainAssembly": {
                "$id": "2", "Filename": staged_main.name, "Version": version, "MinimumFirmware": args.min_firmware,
                "Hash": md5_hex(staged_main), "Source": f"{asm_name}.clz", "Path": f"{asm_name}.clz",
                "LocalPath": "", "Dependencies": dep_items, "Resources": res_items,
            },
        }
        (stage / "manifest.ser").write_bytes(deterministic_gzip(json.dumps(model, ensure_ascii=False, separators=(",", ":")).encode("utf-8")))

        out_dir.mkdir(parents=True, exist_ok=True)
        out_clz = out_dir / f"{asm_name}.clz"
        out_dll = out_dir / main_dll.name
        leading = [f"{asm_name}.config", staged_main.name, "manifest.info", "manifest.ser"]
        stored = {"manifest.ser", "SimplSharpData.dat", "SimplSharpData.dat.der"}
        names = leading + sorted({p.name for p in stage.iterdir()} - set(leading))
        with zipfile.ZipFile(out_clz, "w") as z:
            for name in names:
                info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_STORED if name in stored else zipfile.ZIP_DEFLATED
                info.create_system = 0
                info.external_attr = 32
                info.flag_bits = 0
                raw = (stage / name).read_bytes()
                if info.compress_type == zipfile.ZIP_DEFLATED:
                    z.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
                else:
                    z.writestr(info, raw, compress_type=zipfile.ZIP_STORED)
        shutil.copy2(main_dll, out_dll)

        print(json.dumps({
            "ok": True,
            "assemblyName": asm_name,
            "version": version,
            "configuration": args.configuration,
            "signerThumbprint": EXPECTED_SIGNER,
            "clz": str(out_clz),
            "clzSize": out_clz.stat().st_size,
            "clzSha256": sha256_hex(out_clz),
            "dll": str(out_dll),
            "dllSize": out_dll.stat().st_size,
            "dllSha256": sha256_hex(out_dll),
            "entries": names,
        }, indent=2))
        return 0
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 1
    finally:
        if work_dir is not None and work_dir.exists():
            shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
