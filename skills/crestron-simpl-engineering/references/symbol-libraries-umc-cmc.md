# User Symbol Libraries (`.umc` / `.cmc`)

## Directory Layout (`smpwin.ini`)
SIMPL Windows resolves user libraries from:
- `UserMacros`: `C:\Users\Public\Documents\Crestron\SIMPL\Usrmacro` (`.umc` user modules)
- `UserSPlus`: `C:\Users\Public\Documents\Crestron\SIMPL\Usrsplus` (`.usp`/`.ush`/`.clz`)
- `UserDB`: `C:\Users\Public\Documents\Crestron\UserDB` (user IR/device databases)
- `ProgramDefault`: `C:\Users\Public\Documents\Crestron\SIMPL\Programs`

Projects may keep `.usp`/`.ush`/`.clz` next to the `.smw` (project folder) and pass the project folder to `ReloadTheLibrariesWithOptions(0, 1, <projectDir>)` for reproducible builds.

## `.umc` (User Module) vs `.cmc` (Crestron Module)
- **`.umc`**: Editable User Macro in the same `ObjTp` text format as `.smw`, using an internal `DefineArguments` block (`SmC=157`, `Nm=DefineArguments`) to expose external inputs, outputs, and parameters.
- **`.cmc`**: Built-in Crestron Module shipped inside `C:\Program Files (x86)\Crestron\Cresdb\Modules\` (`Sgntr=CresMacro`). Treat as read-only reference; copy to a `.umc` via `CmSmplLt.CopyCrestronModuleToUser(strCrestronModule, strDestination)` if customization is required.
- **Instantiating `.umc`/`.cmc` in `.smw`:** do not guess `SmC` numbers in raw text — insert via `CmSmplLt.SmpWinLt` or clone an instance already saved by SIMPL Windows to keep exact `SmC`, pin counts, and parameter ordering. After editing any `.umc`, `.usp`, or `.clz`, call `RefreshSymbolLibWithOptions` or `ReloadTheLibrariesWithOptions(0, 1, <projectDir>)` and re-check `.smw` completeness before compiling.

## `CmSmplLt.SmpWinLt` APIs for Module Libraries
- `NewUserModule(lSymTreeCat)` / `GetModuleDefArgHandle()`
- `SetModuleComment(sComment)`, `SetModuleHint(sHint)`, `SetModuleProgrammer(sProgrammer)`, `SetModuleDealer(sDealer)`
- `SetModuleSymbolTreeCategories(sSymTreeCats, sCustomName)`
- `SetModuleTargetControlSystems(lTgtCtrlSysMask)`
- `setUserMacroFolder(strFolder)`, `setUserSplusFolder(strFolder)`
- `RefreshSymbolLibWithOptions(sProjPath, lDontClearErrLogInRefresh)`
- `ReloadTheLibrariesWithOptions(iRefreshSymOnly, lDontClearErrLogInRefresh, sProjPath)`
- `CopyCrestronModuleToUser(strCrestronModule, strDestination)`

## Rules
- Prefer keeping project-local `.usp`/`.ush`/`.clz`/`.umc` beside the `.smw` for reproducible builds in Git.
- Never overwrite files in `C:\Program Files (x86)\Crestron\Cresdb\Modules\`.
- Validate any `.umc` dependency is present in the project folder or `_archive.zip` when archiving/compiling.
