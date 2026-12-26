#!/usr/bin/env python3
"""Scaffold a Crestron SIMPL# Compact Framework 3.5 solution (.sln), .csproj, and optional .usp wrapper."""
from __future__ import annotations

import argparse
import json
import re
import sys
import uuid
from pathlib import Path

NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)*$")
VER_RE = re.compile(r"^\d+\.\d+\.\d+\.\d+$")


def csproj_xml(name: str, version: str, proj_guid: str, include_reflection: bool) -> str:
    reflection_ref = (
        """
    <Reference Include="SimplSharpReflectionInterface">
      <HintPath>$(CrestronProgrammingPath)\\Libraries\\SimplSharpReflectionInterface.dll</HintPath>
      <Private>True</Private>
    </Reference>"""
        if include_reflection
        else ""
    )
    return f"""<?xml version="1.0" encoding="utf-8"?>
<Project ToolsVersion="4.0" DefaultTargets="Build" xmlns="http://schemas.microsoft.com/developer/msbuild/2003">
  <PropertyGroup>
    <Configuration Condition=" '$(Configuration)' == '' ">Debug</Configuration>
    <Platform Condition=" '$(Platform)' == '' ">AnyCPU</Platform>
    <ProjectGuid>{{{proj_guid}}}</ProjectGuid>
    <OutputType>Library</OutputType>
    <RootNamespace>{name}</RootNamespace>
    <AssemblyName>{name}</AssemblyName>
    <Version>{version}</Version>
    <AssemblyVersion>{version}</AssemblyVersion>
    <FileVersion>{version}</FileVersion>
    <Product>{name}</Product>
    <TargetFrameworkVersion>v3.5</TargetFrameworkVersion>
    <NoStdLib>true</NoStdLib>
    <GenerateAssemblyInfo>false</GenerateAssemblyInfo>
    <CscToolPath>$(WINDIR)\\Microsoft.NET\\Framework\\v3.5</CscToolPath>
    <CscToolExe>csc.exe</CscToolExe>
    <TargetCompactFramework>true</TargetCompactFramework>
    <FrameworkRegistryBase>Software\\Microsoft\\.NETCompactFramework</FrameworkRegistryBase>
    <CompactFrameworkPath Condition=" '$(CompactFrameworkPath)' == '' ">$(ProgramFiles(x86))\\Microsoft.NET\\SDK\\CompactFramework\\v3.5\\WindowsCE</CompactFrameworkPath>
    <CrestronProgrammingPath Condition=" '$(CrestronProgrammingPath)' == '' ">$(ProgramFiles(x86))\\Crestron\\Cresdb\\Programming</CrestronProgrammingPath>
    <CrestronReferencePath Condition=" '$(CrestronReferencePath)' == '' ">$(CrestronProgrammingPath)\\Libraries\\Required References</CrestronReferencePath>
    <CrestronCryptographyReference Condition=" '$(CrestronCryptographyReference)' == '' ">$(CrestronProgrammingPath)\\Libraries\\SimplSharpCryptographyInterface.dll</CrestronCryptographyReference>
  </PropertyGroup>
  <PropertyGroup Condition=" '$(Configuration)|$(Platform)' == 'Debug|AnyCPU' ">
    <OutputPath>bin\\Debug\\</OutputPath>
    <DebugSymbols>true</DebugSymbols>
    <DebugType>full</DebugType>
    <Optimize>false</Optimize>
    <DefineConstants>DEBUG;TRACE</DefineConstants>
    <WarningLevel>4</WarningLevel>
  </PropertyGroup>
  <PropertyGroup Condition=" '$(Configuration)|$(Platform)' == 'Release|AnyCPU' ">
    <OutputPath>bin\\Release\\</OutputPath>
    <DebugType>pdbonly</DebugType>
    <Optimize>true</Optimize>
    <DefineConstants>TRACE</DefineConstants>
    <WarningLevel>4</WarningLevel>
  </PropertyGroup>
  <ItemGroup>
    <Reference Include="mscorlib">
      <HintPath>$(CompactFrameworkPath)\\mscorlib.dll</HintPath>
      <Private>False</Private>
    </Reference>
    <Reference Include="System">
      <HintPath>$(CompactFrameworkPath)\\System.dll</HintPath>
      <Private>False</Private>
    </Reference>
    <Reference Include="System.Core">
      <HintPath>$(CompactFrameworkPath)\\System.Core.dll</HintPath>
      <Private>False</Private>
    </Reference>
    <Reference Include="SimplSharpHelperInterface">
      <HintPath>$(CrestronReferencePath)\\SimplSharpHelperInterface.dll</HintPath>
      <Private>True</Private>
    </Reference>
    <Reference Include="SimplSharpCustomAttributesInterface">
      <HintPath>$(CrestronReferencePath)\\SimplSharpCustomAttributesInterface.dll</HintPath>
      <Private>True</Private>
    </Reference>
    <Reference Include="SimplSharpCryptographyInterface">
      <HintPath>$(CrestronCryptographyReference)</HintPath>
      <Private>True</Private>
    </Reference>{reflection_ref}
  </ItemGroup>
  <ItemGroup>
    <Compile Include="**\\*.cs" Exclude="bin\\**;obj\\**" />
  </ItemGroup>
  <Import Project="$(WINDIR)\\Microsoft.NET\\Framework\\v3.5\\Microsoft.CSharp.targets" />
</Project>
"""


def sln_text(name: str, proj_guid: str) -> str:
    return f"""Microsoft Visual Studio Solution File, Format Version 12.00
# Visual Studio Version 17
Project("{{FAE04EC0-301F-11D3-BF4B-00C04F79EFBC}}") = "{name}", "{name}\\{name}.csproj", "{{{proj_guid}}}"
EndProject
Global
\tGlobalSection(SolutionConfigurationPlatforms) = preSolution
\t\tDebug|Any CPU = Debug|Any CPU
\t\tRelease|Any CPU = Release|Any CPU
\tEndGlobalSection
\tGlobalSection(ProjectConfigurationPlatforms) = postSolution
\t\t{{{proj_guid}}}.Debug|Any CPU.ActiveCfg = Debug|Any CPU
\t\t{{{proj_guid}}}.Debug|Any CPU.Build.0 = Debug|Any CPU
\t\t{{{proj_guid}}}.Release|Any CPU.ActiveCfg = Release|Any CPU
\t\t{{{proj_guid}}}.Release|Any CPU.Build.0 = Release|Any CPU
\tEndGlobalSection
EndGlobal
"""


def assembly_info_cs(name: str, version: str) -> str:
    return f"""using System.Reflection;

[assembly: AssemblyTitle("{name}")]
[assembly: AssemblyProduct("{name}")]
[assembly: AssemblyVersion("{version}")]
"""


def example_cs(name: str) -> str:
    return f"""using System;
using Crestron.SimplSharp;

namespace {name}
{{
    public class ExampleModule
    {{
        public delegate void StatusCallback(ushort isReady, SimplSharpString message);

        private StatusCallback _onStatus;
        public StatusCallback OnStatus
        {{
            get {{ return _onStatus; }}
            set {{ _onStatus = value; }}
        }}

        public void Initialize(SimplSharpString label)
        {{
            string text = label == null ? string.Empty : label.ToString();
            StatusCallback cb = _onStatus;
            if (cb != null)
            {{
                cb(1, new SimplSharpString("Ready: " + text));
            }}
        }}

        public SimplSharpString Echo(SimplSharpString input)
        {{
            return new SimplSharpString("ECHO:" + (input == null ? string.Empty : input.ToString()));
        }}
    }}
}}
"""


def example_usp(name: str, version_short: str) -> str:
    sym = f"{name} Example v{version_short}"
    return f"""/*******************************************************************************************
  Module    : {sym}
  Version History:
    v{version_short} - Initial dual-target SIMPL+ wrapper.
*******************************************************************************************/
#SYMBOL_NAME "{sym}"
#CATEGORY "46" "{name}"
#DEFAULT_VOLATILE
#ENABLE_STACK_CHECKING
#ENABLE_TRACE

#HELP_BEGIN
Example SIMPL+ wrapper calling {name}.ExampleModule.

INPUTS:
  Initialize : [Digital] Rising edge initializes the SIMPL# module.
  Input$     : [Serial] Text echoed back on Echo_Fb$.

OUTPUTS:
  Is_Ready_Fb : [Digital] 1 when initialized.
  Status_Fb$  : [Serial] Status message from SIMPL#.
  Echo_Fb$    : [Serial] Echoed text returned from SIMPL#.

PARAMETERS:
  Label : [String] Instance label passed to Initialize().
#HELP_END

#USER_SIMPLSHARP_LIBRARY "{name}"

DIGITAL_INPUT  Initialize, _SKIP_;
STRING_INPUT   Input$[128];

DIGITAL_OUTPUT Is_Ready_Fb, _SKIP_;
STRING_OUTPUT  Status_Fb$, Echo_Fb$;

STRING_PARAMETER _SKIP_, _SKIP_, _SKIP_, _SKIP_, Label[64];

#BEGIN_PARAMETER_PROPERTIES Label
  propValidUnits = unitString;
  propDefaultUnit = unitString;
  propDefaultValue = "Main";
#END_PARAMETER_PROPERTIES

ExampleModule g_Module;

Callback Function HandleStatus(INTEGER isReady, STRING message)
{{
    Is_Ready_Fb = isReady;
    Status_Fb$ = message;
}}

PUSH Initialize
{{
    g_Module.Initialize(Label);
}}

CHANGE Input$
{{
    Echo_Fb$ = g_Module.Echo(Input$);
}}

Function Main()
{{
    WaitForInitializationComplete();
    RegisterDelegate(g_Module, OnStatus, HandleStatus);
}}
"""


def write_crlf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True, help="Assembly / root namespace (e.g. Acme.MyBridge)")
    parser.add_argument("--out", required=True, type=Path, help="Output solution directory")
    parser.add_argument("--version", default="1.0.0.0")
    parser.add_argument("--with-usp", action="store_true", help="Also generate a matching SIMPL+ wrapper under SIMPL/")
    parser.add_argument("--with-reflection", action="store_true", help="Include SimplSharpReflectionInterface.dll")
    parser.add_argument("--force", action="store_true", help="Overwrite existing generated files")
    args = parser.parse_args()

    if not NAME_RE.match(args.name) or len(args.name) > 64:
        print(json.dumps({"ok": False, "error": f"invalid C# assembly/namespace name (no hyphens): {args.name}"}), file=sys.stderr)
        return 2
    if not VER_RE.match(args.version):
        print(json.dumps({"ok": False, "error": f"version must be A.B.C.D: {args.version}"}), file=sys.stderr)
        return 2

    root = args.out.resolve()
    proj_dir = root / args.name
    proj_guid = str(uuid.uuid5(uuid.NAMESPACE_DNS, args.name)).upper()
    created = []

    sln_path = root / f"{args.name}.sln"
    csproj_path = proj_dir / f"{args.name}.csproj"
    asm_path = proj_dir / "Properties" / "AssemblyInfo.cs"
    cls_path = proj_dir / "ExampleModule.cs"
    gi_path = root / ".gitignore"

    planned = [sln_path, csproj_path, asm_path, cls_path, gi_path]
    if args.with_usp:
        short_ver = ".".join(args.version.split(".")[:2])
        usp_path = root / "SIMPL" / f"{args.name}_Example_v{short_ver}.usp"
        planned.append(usp_path)
    existing = [str(p) for p in planned if p.exists()]
    if existing and not args.force:
        print(json.dumps({"ok": False, "error": "target_files_exist_use_force", "existing": existing}), file=sys.stderr)
        return 1

    write_crlf(sln_path, sln_text(args.name, proj_guid))
    write_crlf(csproj_path, csproj_xml(args.name, args.version, proj_guid, args.with_reflection))
    write_crlf(asm_path, assembly_info_cs(args.name, args.version))
    write_crlf(cls_path, example_cs(args.name))
    write_crlf(gi_path, "bin/\nobj/\nbuild/\ndist/\n*.ush\n*.clz\n")
    created.extend([str(sln_path), str(csproj_path), str(asm_path), str(cls_path), str(gi_path)])

    if args.with_usp:
        write_crlf(usp_path, example_usp(args.name, short_ver))
        created.append(str(usp_path))

    print(json.dumps({"ok": True, "name": args.name, "version": args.version, "project": str(csproj_path), "files": created}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
