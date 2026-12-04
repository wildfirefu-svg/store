# W-18 owner bootstrap: gate 27 revision v3 (static review request)

Status: review request only.  Nothing described here was executed.  No
PowerShell file was materialised, no signature or trust decision was taken,
nothing was copied or deployed, no directory and no account was created, and
ticket 011 remains unconsumed.  The only write made for this revision is this
document.

Authority: ADJ-20261125-002, item 6.  It authorises exactly one new file in v7
and fixes its content to four things: the static difference, one reconstructable
body identity in caliber A, the P1 external delivery matrix, and the positive
and negative branch contrast.  It does not authorise a one-shot execution.

Predecessor: v7/owner-bootstrap-m2-joint-v2-review.md, 40046 bytes,
27312F6C7C4AB494ECFD3AD39BC1D7DFA6EE8BA868714B8D33D341691B9E2CAC, 674 lines.
It is kept unmodified; this file supersedes none of it.

## 0  Contents

  1. Inputs and their pins (section 1)
  2. Identity of the body in this revision (section 2)
  3. The three rejections of ADJ-20261125-002 and their fixes (section 3)
  4. Static scenarios: three positive baselines and three negative branches (4)
  5. P1 external delivery matrix and the two delivery timelines (section 5)
  6. The body, its extraction rule and its parse result (section 6)
  7. What was not done (section 7)
  8. What is still undecided (section 8)
  9. Residual risks (section 9)

## 1  Inputs

| Input | Bytes | SHA-256 |
| --- | --- | --- |
| v7/owner-bootstrap-m2-joint-v2-review.md | 40046 | 27312F6C7C4AB494ECFD3AD39BC1D7DFA6EE8BA868714B8D33D341691B9E2CAC |
| docs/handoffs/2026-11-25-w18-m2-v2-gate27-adjudication.md | 3308 | 95AE2B15F312F913144C333FC94A1D04ED90D2517B8CB69F8C439BB19E26F3E5 |
| docs/handoffs/2026-11-25-w18-m2-design-adjudication.md | 2080 | B907FEA311D50A59D0576AE6D898A1BAFB9D4AAF7F65BBE348058FEEDCBA0FA6 |
| v7/erratum-20261123-w18-gate10-variable-shadow.md | 31200 | 7B198C69AC9A2240C20B851232FC7BEBE8EE4AB311FD142AD8D859AE0E55D333 |
| v7/2026-11-21-w18-owner-account-review-r4.md | 43547 | 05DBE0F01252B2DF15173A781AC12F0C9F760DF96B50B649E07EFBA7B7B56B11 |
| docs/handoffs/2026-11-21-w18-owner-account-once-ticket.md | 2856 | A37DE01B53BFC100A6E0C7F252C6340FD07498FCFB9723804AF68C7B284C918C |
| docs/superpowers/specs/2026-11-25-w18-m2-joint-review.md | 6609 | 86D855754C8EF6AEB71B9D9A8CFF8CC7450F2C770FE796E4C34BBA2FEC705AFB |

Three readings of the predecessor that the adjudication corrected are used here
as corrected, and no predecessor byte is touched:

  - the erratum file carries 478 LF bytes and splits into 479 segments; the
    trailing empty segment after the last LF is not an LF;
  - the body comparison sits at predecessor document lines 183-185 (its own
    heading said 184-186);
  - in the predecessor extraction table the caliber B row is 424 lines and
    25729 bytes, which is caliber A plus exactly one LF.

## 2  Identity of the body in this revision

The body is the content of the only powershell fence in this file: one opening
line made of three backticks followed by the word powershell, and one closing
line made of three backticks.  Between them sit 503 lines.

| Caliber | Rule | Bytes | SHA-256 |
| --- | --- | --- | --- |
| A | the 503 content lines joined with LF, no trailing LF | 30348 | 79AC5713EB070B64EF2F458C8B0C90FBB7243033848CA0E81462ABF66F09BBC5 |
| B | caliber A followed by exactly one LF | 30349 | 1F27890BAD03D495A88368ADB7DBD363D049FD0DFE4B3BE6C1DB137D2627DA7B |

The body is ASCII only, contains no CR byte, and no byte order mark.  The
document ends with a single LF after the closing fence.  Nothing in the body
embeds a digest of itself, so caliber A above is the object to pin; the digest
of this whole document is not pinned here and is left to the adjudicator.

## 3  The three rejections of ADJ-20261125-002 and their fixes

### 3.1  Rejection one: the gate rejected its own load

v2 body line 291 had `if (Test-Path -LiteralPath $P1Path) { Stop-Gate 27
'p1_already_present' $P1Path }`.  The adjudication read this correctly: P1 must
already exist whenever the owner loads it from the fixed path, so the branch
rejects the very state it is meant to check.  Absence and exclusive creation
belong to the external delivery stage.

The branch is gone.  Identity is now taken from two independent places, and
neither of them asserts absence:

  - the load path itself: `$PSCommandPath` must be non-empty and must equal
    `$P1Path` ordinally (body lines 323-324);
  - the approved identity supplied on the command line: `$P1ExpectedLength`
    must be at least 1 and `$P1ExpectedSha256` must be 64 hex characters
    (body lines 325-326), and the object at the fixed path must match both,
    by metadata length (330) and by bytes read back from disk (331-333).

Then the object's own ACL is checked: owner in the trusted set (336), DACL
protected (337), and no non-trusted allow ACE carrying any write bit (338-344).

What this proves and what it does not: it proves that a file of exactly the
approved length and digest, with an approved owner and DACL, is present at the
fixed path at check time.  It cannot prove that the executing text is that
file, and it cannot prove that no replacement happened between read-back and
load.  Those two gaps are stated as gaps in section 5, not closed by wording.

### 3.2  Rejection two: the volume-root ACE was judged in the wrong domain

v2 applied one danger mask to every allow ACE, so the volume root's
`(A;OICIIO;SDGXGWGR;;;AU)` with mask 0xE0010000 stopped the run: the mask
contains DELETE (0x10000), and the old code did not distinguish a right that
lands on this object from one that lands only on children.

v3 classifies each ACE in two steps.  First the mask is normalised to 32 bits
and generic bits are expanded into specific rights by `Get-AceRightsKind`
(body lines 196-215).  Then the right is judged where it lands, using the
ACE's own InheritOnly flag (body line 385):

  - danger bits with InheritOnly set, on the root: counted in
    `$rootInheritedDanger` (396).  A projection onto children is not a DELETE
    on this object, and it is not silently dropped either; it is reported.
  - danger bits with InheritOnly set, on the publish parent or the P1 parent:
    `publish_child_danger` or `p1_child_danger` (395).  Those are not expected
    in the pinned baselines, so they stop the gate.
  - danger bits without InheritOnly, anywhere: `<class>_self_danger` (394).

With the pinned root baseline the AU inheritance ACE now yields
Danger = 65536 with InheritOnly set, so it is counted, not raised.

### 3.3  Rejection three: the publish-parent ACL was judged by a whitelist

v2 tested each allow ACE against a 0x116 whitelist, so the legitimate
`(A;OICI;0x1200a9;;;BU)` read/execute ACE on `C:\ProgramData` looked like an
extra dangerous right.  A whitelist also quietly weakens the gate for anything
unlisted.

v3 drops the whitelist and splits the mask into three disjoint classes:
read bits 0x1200A9, create bits 0x116, danger bits 0xD0040.  Any bit that is
none of the three is `Unknown` and stops the gate (392) rather than being
ignored.  For a non-trusted principal:

  - read-only ACEs pass: Danger 0, Create 0, Unknown 0;
  - create bits are judged by target: on the P1 parent they stop
    (`p1_untrusted_create`, 399); on the root they are counted in
    `$rootCreateAces` (400); on the publish parent they are counted in
    `$publishCreateAces` (400);
  - the publish parent's own `(A;CI;DCLCRPCR;;;BU)` ACE therefore yields
    Create = 278 instead of a false positive, and `$preemptAccepted` is set
    only because that count is non-zero (404).  The flag is a report of what
    the pinned ACL already grants, not a claim that the script enforces it.

Nothing was widened to make the baseline pass: the danger bits, the unknown
bits and the protected-DACL requirement are all still fatal, and the exact
SDDL pins are still compared as strings.

## 4  Static scenarios

Two kinds of evidence appear here, and neither is a run of the candidate.  The
mask arithmetic below was evaluated in memory by passing the classifier text
alone to PowerShell 5.1.19041.7181; no ACL was read, no path was touched, and
no script file was created.  The branch order below is read from the printed
body, not executed.

### 4.1  Three positive baselines

P1, root `C:\` as pinned: `(A;;LC;;;AU)` contributes no create, danger or
unknown bit; `(A;OICIIO;SDGXGWGR;;;AU)` classifies as Unknown 0, Danger 65536,
Create 278 with InheritOnly set, so it is counted in `$rootInheritedDanger` and
`$rootCreateAces`; the SYSTEM and Administrators ACEs are skipped as trusted
principals.  Outcome: no stop, both counters reported.

P2, publish parent `C:\ProgramData` as pinned: the CreatorOwner ACE
`(A;OICIIO;GA;;;CO)` is accepted as a placeholder and counted (386-389); the
SYSTEM and Administrators ACEs are skipped; `(A;OICI;0x1200a9;;;BU)`
classifies as Unknown 0, Danger 0, Create 0; `(A;CI;DCLCRPCR;;;BU)`
classifies as Create 278.  Outcome: no stop, `$publishCreateAces` = 1,
`$preemptAccepted` true, and the report prints that value rather than a claim.

P3, P1 parent `C:\Program Files` as pinned: the thirteen ACEs resolve to the
trusted principals (skipped), to read/execute masks that classify as Unknown 0,
Danger 0, Create 0, and to placeholder CreatorOwner ACEs.  The two SIDs that
cannot be resolved offline (`AC` and `S-1-15-2-2`) are counted in
`$unresolvedAces` and still judged by mask, never skipped silently.

Measured mask classification (mask -> Unknown, Danger, Create, Read):

| Mask | Unknown | Danger | Create | Read | Where it appears |
| --- | --- | --- | --- | --- | --- |
| 0xE0010000 | 0 | 65536 | 278 | 1179817 | root AU inheritance ACE |
| 0x1200A9 | 0 | 0 | 0 | 1179817 | read/execute ACEs |
| 0x116 | 0 | 0 | 278 | 0 | ProgramData BU create ACE |
| 0x10000000 | 0 | 852032 | 278 | 1179817 | CreatorOwner generic-all |
| 0x80000000 | 0 | 0 | 0 | 1179785 | generic read |
| 0x120116 | 0 | 0 | 278 | 1179648 | generic write expansion |
| 0x1200A0 | 0 | 0 | 0 | 1179808 | generic execute expansion |
| 0x101 | 0 | 0 | 256 | 1 | read plus write-data |

Negative-control arithmetic in the same evaluation: mask 0x1000 classifies as
Unknown 4096 and would stop at 392; mask 0xFFFFFFFF classifies as Unknown
266403328 and would stop at 392; the 32-bit input -536805376, which is how a
negative int32 enum value arrives, classifies exactly as 0xE0010000, so the
32-bit normalisation is not a cosmetic step.

### 4.2  Three negative branches

N1, name squat.  `$RootPath` present at the start of gate 27 stops the run with
`publish_target_present` (317) before any write.  The publish-time guards are
unchanged and independent: `target_exists` in gate 21 (407), `stage_name_exists`
(409), and gate 25's `publish_conflict` when the rename target appears between
the check and the move.

N2, a direct dangerous right.  The same AU principal with 0x40000 added, but
without InheritOnly, classifies as Danger 262144 and InheritOnly false, so the
run stops at 394 with `root_self_danger`; the same mask on the publish parent
or the P1 parent stops with `publish_self_danger` or `p1_self_danger`.  A
CreatorOwner ACE without InheritOnly stops at 387 with
`<class>_creator_owner_direct`.

N3, identity mismatch.  Each of these stops at 27 with its own label:
`p1_not_file_loaded` (323, path empty, e.g. text passed through the pipeline),
`p1_script_path` (324), `p1_identity_length` (325), `p1_identity_sha256` (326,
wrong shape of the argument), `p1_missing` (327), `p1_reparse` (329),
`p1_length` (330), `p1_read_length` (332), `p1_sha256` (333).  A file of the
right length but wrong bytes, and a file of the right bytes at the wrong path,
both stop.

## 5  P1 external delivery matrix

The adjudication asked for the matrix of what an external, approved tool would
have to provide before the first write, covering tool identity, exact object
identity, required privilege, the security descriptor applied at creation,
exclusive creation, writing the same verified bytes only, alternate-stream
absence, read-back, and anti-replacement up to load.

| # | Requirement | Who must satisfy it | State |
| --- | --- | --- | --- |
| 1 | P1 bytes approved by the owner | owner, by adjudication | not approved |
| 2 | Named tool with a trusted source and a pinned identity | external tool | none qualified |
| 3 | Exact object identity (path, length, SHA-256) | external tool, then 27a | blocked on 1 |
| 4 | Required privilege at the landing parent | external tool, elevated | reasoned, untested |
| 5 | Final security descriptor applied at creation | external tool | reasoned, untested |
| 6 | Exclusive creation (fail if the name exists) | external tool | reasoned, untested |
| 7 | Write only the verified bytes, once | external tool | reasoned, untested |
| 8 | No alternate data stream, no zone marker | external tool | reasoned, untested |
| 9 | Byte read-back of the landed object | external tool | reasoned, untested |
| 10 | No replacement between read-back and load | external tool | untested, open |
| 11 | Fixed load path and parameters | ticket 011 | pinned, unconsumed |
| 12 | Effective policy and signature position at that path | owner, at load time | untested |
| 13 | Post-landing re-check by the loaded text | this body, 27a | static only |

Conclusion for row 2: **there is no qualified tool under the current
authorisation.**  The families considered and why each fails:

  - `icacls`: applies or repairs a DACL after the object exists, and has no
    exclusive-create primitive, so it cannot satisfy rows 5 and 6 together;
  - copy then ACL (`robocopy`, `Copy-Item`, `certutil -decode`): the object is
    created with an inherited descriptor and hardened afterwards, which is the
    opposite of row 5; the window is exactly the window this matrix exists to
    close;
  - a stager compiled by the agent: it would have to verify its own landing,
    which is the circularity ADJ-20261121-012 rejected, and compiling is not
    authorised either;
  - an interactive owner action in a console: it can satisfy 4-9 by hand, but
    it needs the approved bytes of row 1 first, and every hand step is
    unverified unless something external records the result.

Rows 4-10 are therefore reasoned, not measured, and are reported as such.  Row
10 is the one no tool in this document can close; it is a property of the gap
between read-back and load, and only an external observer or a different launch
protocol changes it.

Two timelines, which must not be conflated:

  - T1, before the first write, external: approve the bytes; create the object
    with its final descriptor, exclusively; write exactly those bytes; confirm
    no extra stream; read back length and digest; then release the object for
    loading.  Nothing inside the body can produce T1 evidence, because at T1
    the object does not yet exist and the body is not running.
  - T2, after landing, inside the loaded text: 27a re-reads the fixed path and
    compares length, digest, owner and DACL.  T2 evidence is produced by the
    thing under test, about a file that is already in place.

The body never presents T2 as T1.  Section 3.1 states the same limit inside the
body, in the comment above 27a, and the report line
`STAGE_P1_LANDING_EVIDENCE=none_in_script` restates it at run time.

## 6  The body

```powershell
# =============================================================================
# W18-OWNER-STAGE  (BCL only)  --  review text, not executed
# -----------------------------------------------------------------------------
# Stages two approved bodies into a protected staging directory inside an
# admin-only parent, then publishes that directory under its fixed name by
# rename.  No compiler, no Add-Type, no child process, no temp file, no
# copy-back, no launch of the parent.
# Loading/delivery channel is NOT approved (ADJ-20261122-001, M2).
# Gate 27 is read-only policy; it is not landing evidence for the P1 file.
# P1 identity comes from the load path plus command-line length and sha256;
# this text never embeds its own digest.
#
# Exit codes
#   0  staged and post-publish verification passed
#  10  input doc identity / line model / slice / control pin
#  11  host identity (version, bitness, exe path, length, sha256)
#  19  BCL type or overload precheck
#  20  staging parent (existence, reparse, ancestors, volume, ACL, admin create)
#  21  name precheck (staging name or fixed root already exists)
#  22  create/verify staging directory
#  23  write body file bytes
#  24  read-back or file ACL mismatch
#  25  publish (rename) failed or target appeared
#  26  post-publish member / sha / ACL verification
#  27  loaded identity / volume root / publish parent / P1 parent (read-only)
#  91  unclassified failure
# =============================================================================
param(
  [long]$P1ExpectedLength = 0,
  [string]$P1ExpectedSha256 = ''
)
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'

$HostPath    = 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
$HostBytes   = 455680
$HostSha     = '9785001b0dcf755eddb8af294a373c0b87b2498660f724e76c4d53f9c217c7a3'
$StageParent = 'C:\ProgramData\Microsoft'
$RootPath    = 'C:\ProgramData\W18-Owner-20261121'
$PubParent   = 'C:\ProgramData'
$P1Parent    = 'C:\Program Files'
$P1Path      = 'C:\Program Files\w18-owner-bootstrap-20261121.ps1'
$ParentName  = 'owner-parent-v3.ps1'
$ChildName   = 'w18-readback-v3.ps1'
$R4Doc       = 'G:\project\agent\docs\superpowers\specs\2026-11-20-w18-probe-request\v7\2026-11-21-w18-owner-account-review-r4.md'
$V3Doc       = 'G:\project\agent\docs\superpowers\specs\2026-11-20-w18-probe-request\v7\2026-11-21-w18-readback-v3-review.md'
$R3Doc       = 'G:\project\agent\docs\superpowers\specs\2026-11-20-w18-probe-request\v7\2026-11-21-w18-owner-account-review-r3.md'
$R2Doc       = 'G:\project\agent\docs\superpowers\specs\2026-11-20-w18-probe-request\v7\2026-11-21-w18-owner-account-review-r2.md'
$TicketOnce  = 'G:\project\agent\docs\handoffs\2026-11-21-w18-owner-account-once-ticket.md'
$Adj010      = 'G:\project\agent\docs\handoffs\2026-11-21-w18-owner-account-r4-adjudication.md'
$R4Bytes     = 43547
$R4Sha       = '05dbe0f01252b2df15173a781ac12f0c9f760df96b50b649e07efba7b7b56b11'
$V3Bytes     = 64223
$V3Sha       = 'fc419bdaa25f07e6046ba4adf962f962a998808362d4fe2528cef9c83b55bec6'
$R3Bytes     = 50201
$R3Sha       = '9db71abbf1816cc851df75f69d17e37faf4e851741bc631876090459920b0e46'
$R2Bytes     = 51300
$R2Sha       = 'ccc4f56ac60608403f5b85d2ce978d58aa4b855f393b589189afdf19ed09de88'
$TicketBytes = 2856
$TicketSha   = 'a37de01b53bfc100a6e0c7f252c6340fd07498fcfb9723804af68c7b284c918c'
$Adj010Bytes = 1679
$Adj010Sha   = '1ba05f9dfcaec5cb30a83d715cd22946778e6baed1c320b08019ceedba6238a0'
$ParentBytes = 29816
$ParentSha   = 'f44b8bfb5f294b804561aaf1ddbac1fd94df3402c0da0cdd3c8ab526af2dd8fd'
$ChildBytes  = 51107
$ChildSha    = '15584e39b37115d8da843c67c6e6e105670dbf416e7121abe78d3cd5e508c07a'
$CtrlBytes   = 51047
$CtrlSha     = 'b52b0d038c447b3970238d912fb86acb83dfc5a3afbf70f9d333fb4f11883b0d'

$SidSystem   = 'S-1-5-18'
$SidAdmins   = 'S-1-5-32-544'
$SidUsers    = 'S-1-5-32-545'
$SidTi       = 'S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464'
$SidCreatorOwner = 'S-1-3-0'
$RootSddl    = 'O:S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464G:S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464D:PAI(A;;LC;;;AU)(A;OICIIO;SDGXGWGR;;;AU)(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1200a9;;;BU)'
$PubSddl     = 'O:SYG:SYD:PAI(A;OICIIO;GA;;;CO)(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1200a9;;;BU)(A;CI;DCLCRPCR;;;BU)'
$P1Sddl      = 'O:S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464G:S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464D:PAI(A;OICIIO;GA;;;CO)(A;OICIIO;GA;;;SY)(A;;0x1301bf;;;SY)(A;OICIIO;GA;;;BA)(A;;0x1301bf;;;BA)(A;OICIIO;GXGR;;;BU)(A;;0x1200a9;;;BU)(A;CIIO;GA;;;S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464)(A;;FA;;;S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464)(A;;0x1200a9;;;AC)(A;OICIIO;GXGR;;;AC)(A;;0x1200a9;;;S-1-15-2-2)(A;OICIIO;GXGR;;;S-1-15-2-2)'

$RightsFull  = 2032127
$RightsReadEx= 1179817
$StageDir    = ''

function Get-Sha256Hex([byte[]]$Bytes) {
  $sha = [System.Security.Cryptography.SHA256]::Create()
  try { return ([BitConverter]::ToString($sha.ComputeHash($Bytes))).Replace('-', '').ToLowerInvariant() }
  finally { $sha.Dispose() }
}

function Stop-Gate([int]$Code, [string]$Label, [string]$Detail) {
  Write-Output 'STAGE_RESULT=FAIL'
  Write-Output ("STAGE_CODE={0}" -f $Code)
  Write-Output ("STAGE_LABEL={0}" -f $Label)
  Write-Output ("STAGE_DETAIL={0}" -f $Detail)
  Write-Output ("STAGE_DIR={0}" -f $StageDir)
  exit $Code
}

function Get-DocLines([string]$Path, [long]$Bytes, [string]$Sha, [string]$Tag) {
  $raw = [System.IO.File]::ReadAllBytes($Path)
  if ($raw.Length -ne $Bytes) { Stop-Gate 10 ($Tag + '_bytes') ("{0} != {1}" -f $raw.Length, $Bytes) }
  if ((Get-Sha256Hex $raw) -ne $Sha) { Stop-Gate 10 ($Tag + '_sha256') $Path }
  if ($raw.Length -ge 3 -and $raw[0] -eq 0xEF -and $raw[1] -eq 0xBB -and $raw[2] -eq 0xBF) { Stop-Gate 10 ($Tag + '_bom') $Path }
  $cr = 0
  foreach ($b in $raw) { if ($b -eq 13) { $cr++ } }
  if ($cr -ne 0) { Stop-Gate 10 ($Tag + '_cr') ("{0} CR bytes" -f $cr) }
  $lines = [System.IO.File]::ReadAllLines($Path, [System.Text.Encoding]::UTF8)
  $rebuilt = [System.Text.Encoding]::UTF8.GetBytes((($lines -join "`n") + "`n"))
  if ($rebuilt.Length -ne $raw.Length) { Stop-Gate 10 ($Tag + '_line_model_len') ("{0} != {1}" -f $rebuilt.Length, $raw.Length) }
  for ($bi = 0; $bi -lt $raw.Length; $bi++) {
    if ($rebuilt[$bi] -ne $raw[$bi]) { Stop-Gate 10 ($Tag + '_line_model') ("offset {0}" -f $bi) }
  }
  return ,$lines
}

function Get-Slice([string[]]$Lines, [int]$From, [int]$To) {
  return ,@($Lines[($From - 1)..($To - 1)])
}

function Join-Lf([string[]]$Lines) {
  return ,([System.Text.Encoding]::UTF8.GetBytes(($Lines -join "`n")))
}

function New-StageDirSecurity {
  $sd = New-Object System.Security.AccessControl.DirectorySecurity
  $sd.SetAccessRuleProtection($true, $false)
  $sd.SetOwner((New-Object System.Security.Principal.SecurityIdentifier($SidAdmins)))
  $inherit = [System.Security.AccessControl.InheritanceFlags]'ContainerInherit,ObjectInherit'
  $none = [System.Security.AccessControl.PropagationFlags]::None
  $allow = [System.Security.AccessControl.AccessControlType]::Allow
  $sd.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier($SidSystem)), [System.Security.AccessControl.FileSystemRights]::FullControl, $inherit, $none, $allow)))
  $sd.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier($SidAdmins)), [System.Security.AccessControl.FileSystemRights]::FullControl, $inherit, $none, $allow)))
  $sd.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier($SidUsers)), [System.Security.AccessControl.FileSystemRights]::ReadAndExecute, $inherit, $none, $allow)))
  return $sd
}

function New-StageFileSecurity {
  $sd = New-Object System.Security.AccessControl.FileSecurity
  $sd.SetAccessRuleProtection($true, $false)
  $sd.SetOwner((New-Object System.Security.Principal.SecurityIdentifier($SidAdmins)))
  $none = [System.Security.AccessControl.PropagationFlags]::None
  $flat = [System.Security.AccessControl.InheritanceFlags]::None
  $allow = [System.Security.AccessControl.AccessControlType]::Allow
  $sd.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier($SidSystem)), [System.Security.AccessControl.FileSystemRights]::FullControl, $flat, $none, $allow)))
  $sd.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier($SidAdmins)), [System.Security.AccessControl.FileSystemRights]::FullControl, $flat, $none, $allow)))
  $sd.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier($SidUsers)), [System.Security.AccessControl.FileSystemRights]::ReadAndExecute, $flat, $none, $allow)))
  return $sd
}

function Test-AclExact([string]$Path, [string[]]$ExpectedParts, [bool]$ExpectProtected, [string]$ExpectedOwner) {
  $acl = Get-Acl -LiteralPath $Path
  $ownerReal = $acl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value
  if ($ownerReal -ne $ExpectedOwner) { return ('owner=' + $ownerReal) }
  if ($acl.AreAccessRulesProtected -ne $ExpectProtected) { return 'protection' }
  $actual = @()
  foreach ($ace in $acl.Access) {
    if ($ace.IsInherited) { return 'inherited_ace' }
    $sid = $ace.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value
    $typeVal = [int]$ace.AccessControlType
    $maskVal = [int]$ace.FileSystemRights
    $flagsVal = [int]$ace.InheritanceFlags
    $propVal = [int]$ace.PropagationFlags
    $actual += ('{0};{1};{2};{3};{4}' -f $typeVal, $sid, $maskVal, $flagsVal, $propVal)
  }
  if ($actual.Count -ne $ExpectedParts.Count) { return ('count=' + $actual.Count) }
  foreach ($p in $ExpectedParts) { if (-not ($actual -ccontains $p)) { return ('missing=' + $p) } }
  foreach ($p in $actual) { if (-not ($ExpectedParts -ccontains $p)) { return ('extra=' + $p) } }
  return 'ok'
}

function Get-AceSid([System.Security.AccessControl.FileSystemAccessRule]$Rule) {
  try { return $Rule.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value }
  catch { return ('unresolved:' + $Rule.IdentityReference.Value) }
}

function Write-BodyFile([string]$Path, [byte[]]$Bytes) {
  $fs = New-Object System.IO.FileStream($Path, [System.IO.FileMode]::CreateNew, [System.Security.AccessControl.FileSystemRights]::WriteData, [System.IO.FileShare]::None, 4096, [System.IO.FileOptions]::None, (New-StageFileSecurity))
  try {
    $fs.Write($Bytes, 0, $Bytes.Length)
    $fs.Flush($true)
  }
  finally { $fs.Dispose() }
}

function Test-BodyFile([string]$Path, [byte[]]$Bytes, [string]$Sha, [string[]]$ExpectedParts, [int]$Code, [string]$Tag) {
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { Stop-Gate $Code ($Tag + '_missing') $Path }
  $rb = [System.IO.File]::ReadAllBytes($Path)
  if ($rb.Length -ne $Bytes.Length) { Stop-Gate $Code ($Tag + '_length') ("{0} != {1}" -f $rb.Length, $Bytes.Length) }
  for ($bi = 0; $bi -lt $Bytes.Length; $bi++) {
    if ($rb[$bi] -ne $Bytes[$bi]) { Stop-Gate $Code ($Tag + '_bytes') ("offset {0}" -f $bi) }
  }
  if ((Get-Sha256Hex $rb) -ne $Sha) { Stop-Gate $Code ($Tag + '_sha256') $Path }
  $r = Test-AclExact $Path $ExpectedParts $true $SidAdmins
  if ($r -ne 'ok') { Stop-Gate $Code ($Tag + '_acl') $r }
}

function Get-AceRightsKind([long]$Mask) {
  # Generic bits are exploded into specific rights before classification; a
  # bit that is neither read, create nor danger is returned as Unknown and
  # stops the gate instead of being ignored.
  $genericAll   = [long]268435456
  $genericExec  = [long]536870912
  $genericWrite = [long]1073741824
  $genericRead  = [long]2147483648
  $m = $Mask -band [long]4294967295
  $spec = $m -band (-bnot ($genericAll -bor $genericExec -bor $genericWrite -bor $genericRead))
  if (($m -band $genericRead) -ne 0) { $spec = $spec -bor [long]0x120089 }
  if (($m -band $genericWrite) -ne 0) { $spec = $spec -bor [long]0x120116 }
  if (($m -band $genericExec) -ne 0) { $spec = $spec -bor [long]0x1200A0 }
  if (($m -band $genericAll) -ne 0) { $spec = $spec -bor [long]0x1F01FF }
  $readBits   = ([long]0x1 -bor [long]0x8 -bor [long]0x20 -bor [long]0x80 -bor [long]0x20000 -bor [long]0x100000)
  $createBits = ([long]0x2 -bor [long]0x4 -bor [long]0x10 -bor [long]0x100)
  $dangerBits = ([long]0x40 -bor [long]0x10000 -bor [long]0x40000 -bor [long]0x80000)
  $extra = $spec -band (-bnot ($readBits -bor $createBits -bor $dangerBits))
  return @{ Unknown = $extra; Danger = ($spec -band $dangerBits); Create = ($spec -band $createBits); Read = ($spec -band $readBits) }
}

try {

  # ---- gate 11: host identity ------------------------------------------------
  if ($PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1) {
    Stop-Gate 11 'ps_version' ($PSVersionTable.PSVersion.ToString())
  }
  if (-not [Environment]::Is64BitProcess) { Stop-Gate 11 'not_64bit' '' }
  $proc = [System.Diagnostics.Process]::GetCurrentProcess()
  $exePath = $proc.MainModule.FileName
  if ($exePath -ne $HostPath) { Stop-Gate 11 'host_path' $exePath }
  $exeBytes = [System.IO.File]::ReadAllBytes($HostPath)
  if ($exeBytes.Length -ne $HostBytes) { Stop-Gate 11 'host_bytes' ("{0}" -f $exeBytes.Length) }
  if ((Get-Sha256Hex $exeBytes) -ne $HostSha) { Stop-Gate 11 'host_sha256' '' }

  # ---- gate 19: BCL types and overloads --------------------------------------
  foreach ($tn in @('System.Security.AccessControl.DirectorySecurity',
                    'System.Security.AccessControl.FileSecurity',
                    'System.Security.AccessControl.FileSystemAccessRule',
                    'System.Security.AccessControl.FileSystemRights',
                    'System.Security.AccessControl.InheritanceFlags',
                    'System.Security.AccessControl.PropagationFlags')) {
    if ($null -eq ($tn -as [type])) { Stop-Gate 19 'type_missing' $tn }
  }
  $mCreate = [System.IO.Directory].GetMethod('CreateDirectory', [type[]]@([string], [System.Security.AccessControl.DirectorySecurity]))
  if ($null -eq $mCreate) { Stop-Gate 19 'create_directory_overload' '' }
  $mMove = [System.IO.Directory].GetMethod('Move', [type[]]@([string], [string]))
  if ($null -eq $mMove) { Stop-Gate 19 'directory_move' '' }
  $ctor = [System.IO.FileStream].GetConstructor([type[]]@([string], [System.IO.FileMode], [System.Security.AccessControl.FileSystemRights], [System.IO.FileShare], [int], [System.IO.FileOptions], [System.Security.AccessControl.FileSecurity]))
  if ($null -eq $ctor) { Stop-Gate 19 'filestream_ctor' '' }
  $rightsNames = [enum]::GetNames([System.Security.AccessControl.FileSystemRights])
  if (-not ($rightsNames -ccontains 'FullControl')) { Stop-Gate 19 'rights_fullcontrol' '' }
  if (-not ($rightsNames -ccontains 'ReadAndExecute')) { Stop-Gate 19 'rights_readexecute' '' }
  if ($rightsNames -ccontains 'ReadWrite') { Stop-Gate 19 'rights_readwrite_present' '' }

  # ---- gate 10: documents, line model, slices, control ----------------------
  $r4 = Get-DocLines $R4Doc       $R4Bytes     $R4Sha     'r4'
  $v3 = Get-DocLines $V3Doc       $V3Bytes     $V3Sha     'v3'
  $r3 = Get-DocLines $R3Doc       $R3Bytes     $R3Sha     'r3'
  $r2 = Get-DocLines $R2Doc       $R2Bytes     $R2Sha     'r2'
  $t1 = Get-DocLines $TicketOnce  $TicketBytes $TicketSha 'ticket011'
  $a1 = Get-DocLines $Adj010      $Adj010Bytes $Adj010Sha 'adj010'

  $parentActBytes = Join-Lf (Get-Slice $r4 116 638)
  if ($parentActBytes.Length -ne $ParentBytes) { Stop-Gate 10 'parent_length' ("{0}" -f $parentActBytes.Length) }
  if ((Get-Sha256Hex $parentActBytes) -ne $ParentSha) { Stop-Gate 10 'parent_sha256' '' }

  $v3Body = Get-Slice $v3 36 955
  if ($v3Body.Count -ne 920) { Stop-Gate 10 'v3_body_count' ("{0}" -f $v3Body.Count) }
  $patchR3 = Get-Slice $r3 73 130
  $patchR2 = Get-Slice $r2 87 144
  if ($patchR3.Count -ne 58) { Stop-Gate 10 'patch_r3_count' ("{0}" -f $patchR3.Count) }
  if ($patchR2.Count -ne 58) { Stop-Gate 10 'patch_r2_count' ("{0}" -f $patchR2.Count) }

  $childActBytes = Join-Lf (@($v3Body[0..411]) + $patchR3 + @($v3Body[436..919]))
  $ctrlActBytes  = Join-Lf (@($v3Body[0..411]) + $patchR2 + @($v3Body[436..919]))
  $childActSha = Get-Sha256Hex $childActBytes
  $ctrlActSha  = Get-Sha256Hex $ctrlActBytes
  if ($childActBytes.Length -ne $ChildBytes) { Stop-Gate 10 'child_length' ("{0}" -f $childActBytes.Length) }
  if ($childActSha -ne $ChildSha) { Stop-Gate 10 'child_sha256' $childActSha }
  if ($ctrlActBytes.Length -ne $CtrlBytes) { Stop-Gate 10 'control_length' ("{0}" -f $ctrlActBytes.Length) }
  if ($ctrlActSha -ne $CtrlSha) { Stop-Gate 10 'control_sha256' $ctrlActSha }
  if ($childActSha -eq $ctrlActSha) { Stop-Gate 10 'control_not_distinct' '' }

  # ---- gate 20: staging parent ---------------------------------------------
  if (-not (Test-Path -LiteralPath $StageParent -PathType Container)) { Stop-Gate 20 'stage_parent_missing' $StageParent }
  foreach ($a in @('C:\', 'C:\ProgramData', $StageParent)) {
    if (-not (Test-Path -LiteralPath $a -PathType Container)) { Stop-Gate 20 'ancestor_missing' $a }
    $it = Get-Item -LiteralPath $a -Force
    if (($it.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { Stop-Gate 20 'ancestor_reparse' $a }
  }
  if ([System.IO.Path]::GetPathRoot($StageParent) -ne [System.IO.Path]::GetPathRoot($RootPath)) {
    Stop-Gate 20 'volume_root_mismatch' ($StageParent + ' vs ' + $RootPath)
  }
  $spAcl = Get-Acl -LiteralPath $StageParent
  $spOwner = $spAcl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value
  if (-not (@($SidSystem, $SidAdmins, $SidTi) -contains $spOwner)) { Stop-Gate 20 'stage_parent_owner' $spOwner }
  $trusted = @($SidSystem, $SidAdmins, $SidTi)
  # inherit-only ACEs count too (fail-closed): they hand write access to children
  $writeMask = 0x2 -bor 0x4 -bor 0x10 -bor 0x40 -bor 0x100 -bor 0x10000 -bor 0x40000 -bor 0x80000 -bor 0x40000000 -bor 0x10000000
  $adminCanCreate = $false
  foreach ($ace in $spAcl.Access) {
    if ($ace.AccessControlType -ne [System.Security.AccessControl.AccessControlType]::Allow) { continue }
    $sid = $ace.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value
    $mask = [int]$ace.FileSystemRights
    if ($trusted -contains $sid) {
      if ($sid -eq $SidAdmins -and ((($mask -band 0x4) -ne 0) -or (($mask -band 0x40000000) -ne 0) -or (($mask -band 0x10000000) -ne 0))) {
        $adminCanCreate = $true
      }
      continue
    }
    if (($mask -band $writeMask) -ne 0) { Stop-Gate 20 'stage_parent_nonadmin_write' ("{0};{1}" -f $sid, $mask) }
  }
  if (-not $adminCanCreate) { Stop-Gate 20 'stage_parent_admin_cannot_create' '' }

  # ---- gate 27: loaded identity, volume root, publish parent, P1 parent -----
  # Read-only policy gate: it writes nothing.  It is NOT landing evidence for
  # P1: when this code runs that file is already present, and its absence plus
  # exclusive creation belong to the external delivery stage (see section 6).
  if ([System.IO.Path]::GetDirectoryName($RootPath) -ne $PubParent) { Stop-Gate 27 'publish_parent_path' $RootPath }
  if ([System.IO.Path]::GetDirectoryName($P1Path) -ne $P1Parent) { Stop-Gate 27 'p1_parent_path' $P1Path }
  if (Test-Path -LiteralPath $RootPath) { Stop-Gate 27 'publish_target_present' $RootPath }

  # 27a  loaded-object identity.  Text cannot pin its own bytes, so the
  # approved length and sha256 arrive on the command line and are compared
  # against the object at the fixed load path.  This proves what sits on disk
  # at check time; it cannot prove that the executing text is that object.
  if ([string]::IsNullOrEmpty($PSCommandPath)) { Stop-Gate 27 'p1_not_file_loaded' '' }
  if ($PSCommandPath -ne $P1Path) { Stop-Gate 27 'p1_script_path' $PSCommandPath }
  if ($P1ExpectedLength -lt 1) { Stop-Gate 27 'p1_identity_length' '' }
  if ($P1ExpectedSha256 -notmatch '^[0-9a-fA-F]{64}$') { Stop-Gate 27 'p1_identity_sha256' '' }
  if (-not (Test-Path -LiteralPath $P1Path -PathType Leaf)) { Stop-Gate 27 'p1_missing' $P1Path }
  $p1Item = Get-Item -LiteralPath $P1Path -Force
  if (($p1Item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { Stop-Gate 27 'p1_reparse' $P1Path }
  if ($p1Item.Length -ne $P1ExpectedLength) { Stop-Gate 27 'p1_length' ("{0} != {1}" -f $p1Item.Length, $P1ExpectedLength) }
  $p1DiskBytes = [System.IO.File]::ReadAllBytes($P1Path)
  if ($p1DiskBytes.Length -ne $P1ExpectedLength) { Stop-Gate 27 'p1_read_length' ("{0} != {1}" -f $p1DiskBytes.Length, $P1ExpectedLength) }
  if ((Get-Sha256Hex $p1DiskBytes) -ne $P1ExpectedSha256.ToLowerInvariant()) { Stop-Gate 27 'p1_sha256' $P1Path }
  $p1Acl = Get-Acl -LiteralPath $P1Path
  $p1Owner = $p1Acl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value
  if (-not ($trusted -contains $p1Owner)) { Stop-Gate 27 'p1_file_owner' $p1Owner }
  if (-not $p1Acl.AreAccessRulesProtected) { Stop-Gate 27 'p1_file_dacl_unprotected' $P1Path }
  foreach ($ace in $p1Acl.Access) {
    if ($ace.AccessControlType -ne [System.Security.AccessControl.AccessControlType]::Allow) { continue }
    $fileSid = Get-AceSid $ace
    if ($trusted -contains $fileSid) { continue }
    $fileMask = (([long]$ace.FileSystemRights) -band [long]4294967295)
    if (($fileMask -band $writeMask) -ne 0) { Stop-Gate 27 'p1_file_untrusted_write' ("{0};{1}" -f $fileSid, $fileMask) }
  }

  # 27b  identity of the three policy objects: owner, protection, and the exact
  # SDDL compared ordinally.  A case-insensitive compare would accept a
  # rewritten ACE and still call the DACL equal.
  $pathSpecs = @(
    @{ Path = 'C:\'; Sddl = $RootSddl; Class = 'root' },
    @{ Path = $PubParent; Sddl = $PubSddl; Class = 'publish' },
    @{ Path = $P1Parent; Sddl = $P1Sddl; Class = 'p1' }
  )
  $pathAcls = @()
  foreach ($spec in $pathSpecs) {
    if (-not (Test-Path -LiteralPath $spec.Path -PathType Container)) { Stop-Gate 27 ($spec.Class + '_missing') $spec.Path }
    $pi = Get-Item -LiteralPath $spec.Path -Force
    if (($pi.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { Stop-Gate 27 ($spec.Class + '_reparse') $spec.Path }
    $pa = Get-Acl -LiteralPath $spec.Path
    $po = $pa.GetOwner([System.Security.Principal.SecurityIdentifier]).Value
    if (-not ($trusted -contains $po)) { Stop-Gate 27 ($spec.Class + '_owner') $po }
    if (-not $pa.AreAccessRulesProtected) { Stop-Gate 27 ($spec.Class + '_dacl_unprotected') $spec.Path }
    if ($pa.Sddl -cne $spec.Sddl) { Stop-Gate 27 ($spec.Class + '_sddl_drift') ($spec.Path + ' :: ' + $pa.Sddl) }
    $pathAcls += @{ Class = $spec.Class; Acl = $pa }
  }

  # 27c  semantics, per principal and per applicability domain.  A right is
  # judged where it lands: an InheritOnly ACE lands on children only, so its
  # DELETE is not a DELETE on this object and is judged as a projection
  # rather than dropped.
  $preemptAccepted = $false
  $placeholderAces = 0
  $unresolvedAces = 0
  $rootInheritedDanger = 0
  $rootCreateAces = 0
  $publishCreateAces = 0
  foreach ($entry in $pathAcls) {
    $cls = $entry.Class
    foreach ($ace in $entry.Acl.Access) {
      if ($ace.AccessControlType -ne [System.Security.AccessControl.AccessControlType]::Allow) { continue }
      $sid = Get-AceSid $ace
      if ($sid -like 'unresolved:*') { $unresolvedAces++ }
      if ($trusted -contains $sid) { continue }
      $m = (([long]$ace.FileSystemRights) -band [long]4294967295)
      $inhOnly = (($ace.PropagationFlags -band [System.Security.AccessControl.PropagationFlags]::InheritOnly) -ne 0)
      if ($sid -eq $SidCreatorOwner) {
        if (-not $inhOnly) { Stop-Gate 27 ($cls + '_creator_owner_direct') ("{0}" -f $m) }
        $placeholderAces++
        continue
      }
      $kind = Get-AceRightsKind $m
      if ($kind.Unknown -ne 0) { Stop-Gate 27 ($cls + '_unexplained_rights') ("{0};{1};{2}" -f $sid, $m, $kind.Unknown) }
      if ($kind.Danger -ne 0) {
        if (-not $inhOnly) { Stop-Gate 27 ($cls + '_self_danger') ("{0};{1}" -f $sid, $m) }
        if ($cls -ne 'root') { Stop-Gate 27 ($cls + '_child_danger') ("{0};{1}" -f $sid, $m) }
        $rootInheritedDanger++
      }
      if ($kind.Create -ne 0) {
        if ($cls -eq 'p1') { Stop-Gate 27 'p1_untrusted_create' ("{0};{1}" -f $sid, $m) }
        if ($cls -eq 'root') { $rootCreateAces++ } else { $publishCreateAces++ }
      }
    }
  }
  if ($publishCreateAces -gt 0) { $preemptAccepted = $true }

  # ---- gate 21: names -------------------------------------------------------
  if (Test-Path -LiteralPath $RootPath) { Stop-Gate 21 'target_exists' $RootPath }
  $StageDir = Join-Path $StageParent ('W18-Stage-' + [System.Guid]::NewGuid().ToString('N'))
  if (Test-Path -LiteralPath $StageDir) { Stop-Gate 21 'stage_name_exists' $StageDir }

  # ---- gate 22: create and verify staging directory -------------------------
  try { [void][System.IO.Directory]::CreateDirectory($StageDir, (New-StageDirSecurity)) }
  catch { Stop-Gate 22 'stage_create_failed' ($_.Exception.GetType().FullName) }
  if (-not (Test-Path -LiteralPath $StageDir -PathType Container)) { Stop-Gate 22 'stage_missing_after_create' $StageDir }
  $stItem = Get-Item -LiteralPath $StageDir -Force
  if (($stItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { Stop-Gate 22 'stage_reparse' $StageDir }
  $stEntries = @(Get-ChildItem -LiteralPath $StageDir -Force)
  if ($stEntries.Count -ne 0) { Stop-Gate 22 'stage_not_empty' ("{0} entries" -f $stEntries.Count) }
  $ageSec = [Math]::Abs(([DateTime]::UtcNow - $stItem.CreationTimeUtc).TotalSeconds)
  if ($ageSec -gt 120) { Stop-Gate 22 'stage_creation_time' ('{0:N1}s' -f $ageSec) }
  $dirParts = @(
    ('0;{0};{1};3;0' -f $SidSystem, $RightsFull),
    ('0;{0};{1};3;0' -f $SidAdmins, $RightsFull),
    ('0;{0};{1};3;0' -f $SidUsers, $RightsReadEx)
  )
  $fileParts = @(
    ('0;{0};{1};0;0' -f $SidSystem, $RightsFull),
    ('0;{0};{1};0;0' -f $SidAdmins, $RightsFull),
    ('0;{0};{1};0;0' -f $SidUsers, $RightsReadEx)
  )
  $r = Test-AclExact $StageDir $dirParts $true $SidAdmins
  if ($r -ne 'ok') { Stop-Gate 22 'stage_acl' $r }

  # ---- gate 23: write both bodies (create-new only) -------------------------
  $parentPath = Join-Path $StageDir $ParentName
  $childPath = Join-Path $StageDir $ChildName
  try { Write-BodyFile $parentPath $parentActBytes }
  catch { Stop-Gate 23 'write_parent' ($_.Exception.GetType().FullName) }
  try { Write-BodyFile $childPath $childActBytes }
  catch { Stop-Gate 23 'write_child' ($_.Exception.GetType().FullName) }

  # ---- gate 24: read-back and per-file ACL ----------------------------------
  Test-BodyFile $parentPath $parentActBytes $ParentSha $fileParts 24 'parent'
  Test-BodyFile $childPath $childActBytes $ChildSha $fileParts 24 'child'

  # ---- gate 25: publish by rename -------------------------------------------
  if (Test-Path -LiteralPath $RootPath) { Stop-Gate 25 'target_exists_before_publish' $RootPath }
  try { [System.IO.Directory]::Move($StageDir, $RootPath) }
  catch {
    $msg = $_.Exception.GetType().FullName + ': ' + $_.Exception.Message
    if (Test-Path -LiteralPath $RootPath) { Stop-Gate 25 'publish_conflict' $msg }
    Stop-Gate 25 'publish_failed' $msg
  }
  $StageDir = $RootPath

  # ---- gate 26: post-publish verification -----------------------------------
  $rootItem = Get-Item -LiteralPath $RootPath -Force
  if (($rootItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { Stop-Gate 26 'root_reparse' $RootPath }
  $items = @(Get-ChildItem -LiteralPath $RootPath -Force)
  if ($items.Count -ne 2) { Stop-Gate 26 'root_member_count' ("{0}" -f $items.Count) }
  $names = @($items | ForEach-Object { $_.Name })
  foreach ($n in @($ParentName, $ChildName)) {
    if (-not ($names -ccontains $n)) { Stop-Gate 26 'root_member_missing' $n }
  }
  foreach ($it in $items) { if ($it.PSIsContainer) { Stop-Gate 26 'root_member_is_directory' $it.Name } }
  $r = Test-AclExact $RootPath $dirParts $true $SidAdmins
  if ($r -ne 'ok') { Stop-Gate 26 'root_acl' $r }
  Test-BodyFile (Join-Path $RootPath $ParentName) $parentActBytes $ParentSha $fileParts 26 'post_parent'
  Test-BodyFile (Join-Path $RootPath $ChildName) $childActBytes $ChildSha $fileParts 26 'post_child'

  # ---- report ---------------------------------------------------------------
  Write-Output 'STAGE_RESULT=OK'
  Write-Output ("STAGE_ROOT={0}" -f $RootPath)
  Write-Output ("STAGE_PARENT={0}" -f $StageParent)
  Write-Output ("STAGE_PARENT_NAME={0}" -f $ParentName)
  Write-Output ("STAGE_PARENT_BYTES={0}" -f $parentActBytes.Length)
  Write-Output ("STAGE_PARENT_SHA256={0}" -f $ParentSha)
  Write-Output ("STAGE_CHILD_NAME={0}" -f $ChildName)
  Write-Output ("STAGE_CHILD_BYTES={0}" -f $childActBytes.Length)
  Write-Output ("STAGE_CHILD_SHA256={0}" -f $ChildSha)
  Write-Output ("STAGE_CONTROL_R2_BYTES={0}" -f $ctrlActBytes.Length)
  Write-Output ("STAGE_CONTROL_R2_SHA256={0}" -f $CtrlSha)
  Write-Output 'STAGE_CONTROL_R2_EQUALS_KNOWN=True'
  Write-Output 'STAGE_CONTROL_R2_EQUALS_APPROVED=False'
  Write-Output 'STAGE_GATE27=ok'
  Write-Output 'STAGE_SDDL_COMPARE=ordinal'
  Write-Output 'STAGE_P1_LOADED_IDENTITY=path,length,sha256,acl'
  Write-Output ("STAGE_P1_EXPECTED_BYTES={0}" -f $P1ExpectedLength)
  Write-Output ("STAGE_PUBLISH_PREEMPT_ACCEPTED={0}" -f $preemptAccepted)
  Write-Output ("STAGE_ROOT_INHERITED_DANGER_ACES={0}" -f $rootInheritedDanger)
  Write-Output ("STAGE_ROOT_CREATE_ACES={0}" -f $rootCreateAces)
  Write-Output ("STAGE_PUBLISH_CREATE_ACES={0}" -f $publishCreateAces)
  Write-Output ("STAGE_PLACEHOLDER_ACES={0}" -f $placeholderAces)
  Write-Output ("STAGE_UNRESOLVED_SID_ACES={0}" -f $unresolvedAces)
  Write-Output 'STAGE_PUBLISH_PREEMPT_ENFORCED_BY=gate21_target_exists,gate25_target_exists_before_publish,gate25_publish_conflict'
  Write-Output 'STAGE_P1_LANDING_EVIDENCE=none_in_script'
  Write-Output 'STAGE_COMPILER=none'
  Write-Output 'STAGE_TEMP_FILES=none'
  exit 0
}
catch {
  Stop-Gate 91 'unclassified' ($_.Exception.GetType().FullName + ': ' + $_.Exception.Message)
}
```

## 6.1  Extraction rule

Take the lines strictly between the opening fence and the closing fence: that
is 503 lines, the first of which is the banner comment and the last of which is
the closing brace of the `catch` block.  Join them with a single LF between
consecutive lines and do not append a trailing LF: the result is caliber A,
30348 bytes, SHA-256 79AC5713EB070B64EF2F458C8B0C90FBB7243033848CA0E81462ABF66F09BBC5.
Appending exactly one LF gives caliber B, 30349 bytes,
1F27890BAD03D495A88368ADB7DBD363D049FD0DFE4B3BE6C1DB137D2627DA7B.
Both calibers are stated because a reader who round-trips the fence with a
text editor will most likely produce B; a reader who writes the slice without a
final newline produces A.  The gate does not care which one is used, as long as
the length and digest supplied on the command line describe the byte stream
that was actually placed at the fixed path.

## 6.2  Parse result

The caliber A string was handed to `[System.Management.Automation.Language.Parser]::ParseInput`
in memory, on PowerShell 5.1.19041.7181, through standard input; no .ps1 file
was written.  Result: 4762 tokens, 0 parse errors.  A parse result is a syntax
fact only; it says nothing about the semantics of a single branch, and it is
not a review.

## 7  What was not done

  - no PowerShell file was materialised, so nothing here can be mistaken for a
    candidate;
  - no signature, no trust-store change, no execution-policy change;
  - no copy, no deployment, no publish directory, no staging directory;
  - no account was created and no group was modified;
  - no candidate run, no W run, no probe;
  - no ACL was written and no path outside this document was modified;
  - the only PowerShell processes started were two short in-memory
    evaluations: the parse above, and the mask arithmetic reported in section 4.

## 8  Still undecided

  Q1.  Whether the matrix conclusion of section 5, row 2 ("no qualified
  tool"), satisfies item 3 of ADJ-20261125-002, or whether the adjudication
  expects a named tool anyway, with rows 4-10 marked untested.

  Q2.  Whether `$PSCommandPath -ne $P1Path` is accepted as the load-path
  identity check.  It is an ordinal string comparison with no normalisation,
  so a launch through a differently spelled but equivalent path would stop the
  run.  That is the conservative direction, but it is a choice, and it is
  stated here rather than hidden in code.

  Q3.  Whether 27a may read the fixed path at all, given that reading the
  landed object is the only way to report T2, and whether the adjudication
  wants that read paired with an external record of the same facts.

  Q4.  Whether `$preemptAccepted` belongs in the report.  It reports what the
  pinned publish-parent ACL already grants; it is not evidence that the script
  prevents preemption, and the adjacent line names the three gates that do.

## 9  Residual risks

  1.  Time of check to time of use.  The bytes are read, hashed and then the
      text runs; nothing in the body closes the gap between 333 and the first
      statement of gate 11.
  2.  SDDL string equality is ordinal, so a semantically identical DACL
      rendered in a different order, or by a different OS build, stops the run.
      This is deliberate: an acceptance rule based on semantic equality would
      accept a rewritten DACL.
  3.  Two SIDs in the pinned P1-parent SDDL cannot be resolved in this
      session.  They are counted and judged by mask, not resolved, so a claim
      about who they are would be unsupported.
  4.  Generic-bit expansion attributes create rights to a generic write ACE.
      That is correct for a directory and conservative for a file, and it
      makes the classifier stricter than a bit-by-bit reading.
  5.  Every counter in the report block is a count, not a verdict.  Only the
      exit code is a verdict, and `exit 0` is reachable only after all gates
      above it have passed.
