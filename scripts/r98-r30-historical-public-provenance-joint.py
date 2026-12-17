#!/usr/bin/env python3
"""Bind and retain two historical PUBLIC Hugging Face API provenance snapshots.
The only recovered bytes are the two historical onnx-tree JSON responses, not
private source/model archives or weights. Fresh input acquisition and live
metadata checks remain mandatory, and their raw bytes stay separate. Historical
security statuses must not be interpreted as a fresh security assessment."""
import base64,hashlib,json,pathlib,shutil,sys,zipfile
HISTORICAL={
    "751bff37182d3f1213fa05d7196b954e230abad9": (
        'W3sidHlwZSI6ImZpbGUiLCJvaWQiOiJlMGZkYjM0Yjg1NzM1Zjg0MzMxNmFhMzYwNGM0MzE1ODNhNTNiMTNiIiwic2l6ZSI6OTAz'
        'ODc2MDYsImxmcyI6eyJvaWQiOiI3NTljM2NkMmI3ZmU3ZTkzOTMzYWQyM2M0YzkxODFiNzM5NjQ0MmEyZWQ3NDZlYzdjMWQ0NjE5'
        'MmM0NjljNDZlIiwic2l6ZSI6OTAzODc2MDYsInBvaW50ZXJTaXplIjoxMzN9LCJ4ZXRIYXNoIjoiYjdkOWQ1Y2IxZDMyMWJhNjJm'
        'OTg1Y2IwNGI5YTc3NjBkNjQxYTY2NmJlMzE2ZjYxZjZjYTRiMzdhMDIyMGZkOSIsInBhdGgiOiJvbm54L21vZGVsLm9ubngiLCJs'
        'YXN0Q29tbWl0Ijp7ImlkIjoiMDhhMzA4ZjYyOGJjOWQ2Nzc0Yjc5MjJmMzE5ZWIxYjY1YWZhMWE4MiIsInRpdGxlIjoiVXBsb2Fk'
        'IGZvbGRlciB1c2luZyBodWdnaW5nZmFjZV9odWIiLCJkYXRlIjoiMjAyMy0wNS0yN1QxNTo1NDoxNS4wMDBaIn0sInNlY3VyaXR5'
        'RmlsZVN0YXR1cyI6eyJzdGF0dXMiOiJzYWZlIiwicHJvdGVjdEFpU2NhbiI6eyJzdGF0dXMiOiJzYWZlIiwibWVzc2FnZSI6IlRo'
        'aXMgZmlsZSBoYXMgbm8gc2VjdXJpdHkgZmluZGluZ3MuIiwicmVwb3J0TGluayI6Imh0dHBzOi8vaW5zaWdodHMtZGIucGFsb2Fs'
        'dG9uZXR3b3Jrcy5jb20vbW9kZWxzL1hlbm92YS9hbGwtTWluaUxNLUw2LXYyLzc1MWJmZjM3MTgyZDNmMTIxM2ZhMDVkNzE5NmI5'
        'NTRlMjMwYWJhZDkvZmlsZXM/YmxvYi1pZD1lMGZkYjM0Yjg1NzM1Zjg0MzMxNmFhMzYwNGM0MzE1ODNhNTNiMTNiJnV0bV9zb3Vy'
        'Y2U9aHVnZ2luZ2ZhY2UifSwiYXZTY2FuIjp7InN0YXR1cyI6InNhZmUiLCJtZXNzYWdlIjoiTm8gc2VjdXJpdHkgaXNzdWVzIGRl'
        'dGVjdGVkIiwicmVwb3J0TGluayI6Imh0dHBzOi8vZmR0bi5haS9haS1zdXBwbHktY2hhaW4vaHVnZ2luZy1mYWNlP3V0bV9zb3Vy'
        'Y2U9aHVnZ2luZ2ZhY2UifSwicGlja2xlSW1wb3J0U2NhbiI6eyJzdGF0dXMiOiJ1bnNjYW5uZWQiLCJwaWNrbGVJbXBvcnRzIjpb'
        'XSwidmVyc2lvbiI6IjAuMC4wIn0sInZpcnVzVG90YWxTY2FuIjp7InN0YXR1cyI6InNhZmUiLCJtZXNzYWdlIjoiMC83NiBlbmdp'
        'bmVzIGRldGVjdCBpdCBhcyBtYWxpY2lvdXMuIiwicmVwb3J0TGluayI6Imh0dHBzOi8vd3d3LnZpcnVzdG90YWwuY29tL2d1aS9m'
        'aWxlLzc1OWMzY2QyYjdmZTdlOTM5MzNhZDIzYzRjOTE4MWI3Mzk2NDQyYTJlZDc0NmVjN2MxZDQ2MTkyYzQ2OWM0NmU/dXRtX3Nv'
        'dXJjZT1odWdnaW5nZmFjZSJ9LCJqRnJvZ1NjYW4iOnsic3RhdHVzIjoidW5zY2FubmVkIiwibWVzc2FnZSI6IlVuc3VwcG9ydGVk'
        'IG1hY2hpbmUtbGVhcm5pbmcgbW9kZWwifX19LHsidHlwZSI6ImZpbGUiLCJvaWQiOiI4NWYyN2VlYWQ2YzNjNDMyNjExZjU5NzIx'
        'Y2U0OTdiYWI0ZDIyZTMwIiwic2l6ZSI6NTM5MTU0NDgsImxmcyI6eyJvaWQiOiIxMDZjNDgwN2Q4NWNlYWYzNTkwZDlkYTljMDdi'
        'M2EyMmRlZDI5YmNjMGQ0NzMzM2RhMGIxYjc0MTQxMGViMTI4Iiwic2l6ZSI6NTM5MTU0NDgsInBvaW50ZXJTaXplIjoxMzN9LCJ4'
        'ZXRIYXNoIjoiN2ViMzE3YjA2MDNmNTJkODY1OTVjZjUyZjJlYjQ5NTY5NGM5NzZjNzUzY2UyMjUzZDIzNzYxN2ZiN2U2NGY1OSIs'
        'InBhdGgiOiJvbm54L21vZGVsX2JuYjQub25ueCIsImxhc3RDb21taXQiOnsiaWQiOiI3NTFiZmYzNzE4MmQzZjEyMTNmYTA1ZDcx'
        'OTZiOTU0ZTIzMGFiYWQ5IiwidGl0bGUiOiJBZGQvdXBkYXRlIHRoZSBxdWFudGl6ZWQgT05OWCBtb2RlbCBmaWxlcyBhbmQgUkVB'
        'RE1FLm1kIGZvciBUcmFuc2Zvcm1lcnMuanMgdjMgKCM1KSIsImRhdGUiOiIyMDI1LTA3LTIyVDE2OjQyOjI0LjAwMFoifSwic2Vj'
        'dXJpdHlGaWxlU3RhdHVzIjp7InN0YXR1cyI6InNhZmUiLCJwcm90ZWN0QWlTY2FuIjp7InN0YXR1cyI6InNhZmUiLCJtZXNzYWdl'
        'IjoiVGhpcyBmaWxlIGhhcyBubyBzZWN1cml0eSBmaW5kaW5ncy4iLCJyZXBvcnRMaW5rIjoiaHR0cHM6Ly9pbnNpZ2h0cy1kYi5w'
        'YWxvYWx0b25ldHdvcmtzLmNvbS9tb2RlbHMvWGVub3ZhL2FsbC1NaW5pTE0tTDYtdjIvNzUxYmZmMzcxODJkM2YxMjEzZmEwNWQ3'
        'MTk2Yjk1NGUyMzBhYmFkOS9maWxlcz9ibG9iLWlkPTg1ZjI3ZWVhZDZjM2M0MzI2MTFmNTk3MjFjZTQ5N2JhYjRkMjJlMzAmdXRt'
        'X3NvdXJjZT1odWdnaW5nZmFjZSJ9LCJhdlNjYW4iOnsic3RhdHVzIjoic2FmZSIsIm1lc3NhZ2UiOiJObyBzZWN1cml0eSBpc3N1'
        'ZXMgZGV0ZWN0ZWQiLCJyZXBvcnRMaW5rIjoiaHR0cHM6Ly9mZHRuLmFpL2FpLXN1cHBseS1jaGFpbi9odWdnaW5nLWZhY2U/dXRt'
        'X3NvdXJjZT1odWdnaW5nZmFjZSJ9LCJwaWNrbGVJbXBvcnRTY2FuIjp7InN0YXR1cyI6InVuc2Nhbm5lZCIsInBpY2tsZUltcG9y'
        'dHMiOltdLCJ2ZXJzaW9uIjoiMC4wLjAifSwidmlydXNUb3RhbFNjYW4iOnsic3RhdHVzIjoic2FmZSIsIm1lc3NhZ2UiOiIwLzc2'
        'IGVuZ2luZXMgZGV0ZWN0IGl0IGFzIG1hbGljaW91cy4iLCJyZXBvcnRMaW5rIjoiaHR0cHM6Ly93d3cudmlydXN0b3RhbC5jb20v'
        'Z3VpL2ZpbGUvMTA2YzQ4MDdkODVjZWFmMzU5MGQ5ZGE5YzA3YjNhMjJkZWQyOWJjYzBkNDczMzNkYTBiMWI3NDE0MTBlYjEyOD91'
        'dG1fc291cmNlPWh1Z2dpbmdmYWNlIn0sImpGcm9nU2NhbiI6eyJzdGF0dXMiOiJ1bnNjYW5uZWQiLCJtZXNzYWdlIjoiVW5zdXBw'
        'b3J0ZWQgbWFjaGluZS1sZWFybmluZyBtb2RlbCJ9fX0seyJ0eXBlIjoiZmlsZSIsIm9pZCI6ImZhZDZiNzE0YjkwM2I1MTU3MTA4'
        'ZTBiZmE1MTU0MWNmYTAxNmVhMmUiLCJzaXplIjo0NTI5NzgyNSwibGZzIjp7Im9pZCI6IjJjZGI1ZTU4MjkxODEzYjZkNmUyNDhl'
        'ZDY5MDEwMTAwMjQ2ODIxYTM2N2ZhMTdiMWI4MWFlOTQ4Mzc0NDUzM2QiLCJzaXplIjo0NTI5NzgyNSwicG9pbnRlclNpemUiOjEz'
        'M30sInhldEhhc2giOiJhOWMyZDlmYTE5NDRhM2FhYWRiMzMxZjdjOWY5ZjdlZDBiYTE3ZTE1YmUwODYwNzc3ZDY1YWUyMDU2MDIy'
        'OGNkIiwicGF0aCI6Im9ubngvbW9kZWxfZnAxNi5vbm54IiwibGFzdENvbW1pdCI6eyJpZCI6ImI5M2M1ODhkMjY4MmJjMmMzY2Vk'
        'MGZhZThhNTBmM2Y0ODAwNDE4NWEiLCJ0aXRsZSI6IkFkZCBmcDE2IE9OTlggd2VpZ2h0cyAoIzEpIiwiZGF0ZSI6IjIwMjQtMDMt'
        'MTJUMDA6NDA6NDMuMDAwWiJ9LCJzZWN1cml0eUZpbGVTdGF0dXMiOnsic3RhdHVzIjoic2FmZSIsInByb3RlY3RBaVNjYW4iOnsi'
        'c3RhdHVzIjoic2FmZSIsIm1lc3NhZ2UiOiJUaGlzIGZpbGUgaGFzIG5vIHNlY3VyaXR5IGZpbmRpbmdzLiIsInJlcG9ydExpbmsi'
        'OiJodHRwczovL2luc2lnaHRzLWRiLnBhbG9hbHRvbmV0d29ya3MuY29tL21vZGVscy9YZW5vdmEvYWxsLU1pbmlMTS1MNi12Mi83'
        'NTFiZmYzNzE4MmQzZjEyMTNmYTA1ZDcxOTZiOTU0ZTIzMGFiYWQ5L2ZpbGVzP2Jsb2ItaWQ9ZmFkNmI3MTRiOTAzYjUxNTcxMDhl'
        'MGJmYTUxNTQxY2ZhMDE2ZWEyZSZ1dG1fc291cmNlPWh1Z2dpbmdmYWNlIn0sImF2U2NhbiI6eyJzdGF0dXMiOiJzYWZlIiwibWVz'
        'c2FnZSI6Ik5vIHNlY3VyaXR5IGlzc3VlcyBkZXRlY3RlZCIsInJlcG9ydExpbmsiOiJodHRwczovL2ZkdG4uYWkvYWktc3VwcGx5'
        'LWNoYWluL2h1Z2dpbmctZmFjZT91dG1fc291cmNlPWh1Z2dpbmdmYWNlIn0sInBpY2tsZUltcG9ydFNjYW4iOnsic3RhdHVzIjoi'
        'dW5zY2FubmVkIiwicGlja2xlSW1wb3J0cyI6W10sInZlcnNpb24iOiIwLjAuMCJ9LCJ2aXJ1c1RvdGFsU2NhbiI6eyJzdGF0dXMi'
        'OiJzYWZlIiwibWVzc2FnZSI6IjAvNzYgZW5naW5lcyBkZXRlY3QgaXQgYXMgbWFsaWNpb3VzLiIsInJlcG9ydExpbmsiOiJodHRw'
        'czovL3d3dy52aXJ1c3RvdGFsLmNvbS9ndWkvZmlsZS8yY2RiNWU1ODI5MTgxM2I2ZDZlMjQ4ZWQ2OTAxMDEwMDI0NjgyMWEzNjdm'
        'YTE3YjFiODFhZTk0ODM3NDQ1MzNkP3V0bV9zb3VyY2U9aHVnZ2luZ2ZhY2UifSwiakZyb2dTY2FuIjp7InN0YXR1cyI6InVuc2Nh'
        'bm5lZCIsIm1lc3NhZ2UiOiJVbnN1cHBvcnRlZCBtYWNoaW5lLWxlYXJuaW5nIG1vZGVsIn19fSx7InR5cGUiOiJmaWxlIiwib2lk'
        'IjoiYmRiMDJkMTFjNDQ0NjE0OGU5MmE5MjEwYWI0ZDEwMTNiMzQ1MGE3MiIsInNpemUiOjIyOTcyMzcwLCJsZnMiOnsib2lkIjoi'
        'YWZkYjZmMWEwZTQ1YjcxNWQwYmI5YjExNzcyZjAzMmMzOTliYWJkMjNiZmMzMWZlZDFjMTcwYWZjODQ4YmRiMSIsInNpemUiOjIy'
        'OTcyMzcwLCJwb2ludGVyU2l6ZSI6MTMzfSwieGV0SGFzaCI6ImM5NmY1ZjFlMmFlZTY0M2JkODE5MWJiNTIwYTNlMTc1ZGI3YjA1'
        'ODIxNTc5YTAyYTcwYWNkZjMxZTY1NWQxOTQiLCJwYXRoIjoib25ueC9tb2RlbF9pbnQ4Lm9ubngiLCJsYXN0Q29tbWl0Ijp7Imlk'
        'IjoiY2IzZDY4MDE0OWJmOWEzMjA5NTY0ZTFiMjdhYjNiYjM1NWI2NTcwNyIsInRpdGxlIjoiUmVuYW1lIG1vZGVsX2ludDgub25u'
        'eCB0byBvbm54L21vZGVsX2ludDgub25ueCIsImRhdGUiOiIyMDI0LTAzLTEyVDAzOjExOjA4LjAwMFoifSwic2VjdXJpdHlGaWxl'
        'U3RhdHVzIjp7InN0YXR1cyI6InNhZmUiLCJwcm90ZWN0QWlTY2FuIjp7InN0YXR1cyI6InVuc2Nhbm5lZCIsInJlcG9ydExpbmsi'
        'OiJodHRwczovL2luc2lnaHRzLWRiLnBhbG9hbHRvbmV0d29ya3MuY29tL21vZGVscy9YZW5vdmEvYWxsLU1pbmlMTS1MNi12Mi83'
        'NTFiZmYzNzE4MmQzZjEyMTNmYTA1ZDcxOTZiOTU0ZTIzMGFiYWQ5L2ZpbGVzP2Jsb2ItaWQ9YmRiMDJkMTFjNDQ0NjE0OGU5MmE5'
        'MjEwYWI0ZDEwMTNiMzQ1MGE3MiZ1dG1fc291cmNlPWh1Z2dpbmdmYWNlIn0sImF2U2NhbiI6eyJzdGF0dXMiOiJzYWZlIiwibWVz'
        'c2FnZSI6Ik5vIHNlY3VyaXR5IGlzc3VlcyBkZXRlY3RlZCIsInJlcG9ydExpbmsiOiJodHRwczovL2ZkdG4uYWkvYWktc3VwcGx5'
        'LWNoYWluL2h1Z2dpbmctZmFjZT91dG1fc291cmNlPWh1Z2dpbmdmYWNlIn0sInBpY2tsZUltcG9ydFNjYW4iOnsic3RhdHVzIjoi'
        'dW5zY2FubmVkIiwicGlja2xlSW1wb3J0cyI6W10sInZlcnNpb24iOiIwLjAuMCJ9LCJ2aXJ1c1RvdGFsU2NhbiI6eyJzdGF0dXMi'
        'OiJzYWZlIiwibWVzc2FnZSI6IjAvNzQgZW5naW5lcyBkZXRlY3QgaXQgYXMgbWFsaWNpb3VzLiIsInJlcG9ydExpbmsiOiJodHRw'
        'czovL3d3dy52aXJ1c3RvdGFsLmNvbS9ndWkvZmlsZS9hZmRiNmYxYTBlNDViNzE1ZDBiYjliMTE3NzJmMDMyYzM5OWJhYmQyM2Jm'
        'YzMxZmVkMWMxNzBhZmM4NDhiZGIxP3V0bV9zb3VyY2U9aHVnZ2luZ2ZhY2UifSwiakZyb2dTY2FuIjp7InN0YXR1cyI6InVuc2Nh'
        'bm5lZCIsIm1lc3NhZ2UiOiJVbnN1cHBvcnRlZCBtYWNoaW5lLWxlYXJuaW5nIG1vZGVsIn19fSx7InR5cGUiOiJmaWxlIiwib2lk'
        'IjoiM2MwZWVkNDM0NDk3Y2Y4NGQ1MTJhOWViMmRlMzdmMWJiYzBhNWQ3OCIsInNpemUiOjU0NTc4NzcyLCJsZnMiOnsib2lkIjoi'
        'YWMwZjk4OTM0NTYwNTc2OTY1MWExOGJiNzk2ZmRhNjIzNWQ5MjFhMzdiZDRhYzA2NWNiNTE3ODFkYTQ0ZDA3OSIsInNpemUiOjU0'
        'NTc4NzcyLCJwb2ludGVyU2l6ZSI6MTMzfSwieGV0SGFzaCI6Ijk3MDg4M2EzZjY1YWEyMmQxNjY3YTIyYzNhOGE1YTJlOTM4YjE3'
        'YzNjYzE5NWNhYjMxNmFiZDViODM1MjUxMWQiLCJwYXRoIjoib25ueC9tb2RlbF9xNC5vbm54IiwibGFzdENvbW1pdCI6eyJpZCI6'
        'Ijc1MWJmZjM3MTgyZDNmMTIxM2ZhMDVkNzE5NmI5NTRlMjMwYWJhZDkiLCJ0aXRsZSI6IkFkZC91cGRhdGUgdGhlIHF1YW50aXpl'
        'ZCBPTk5YIG1vZGVsIGZpbGVzIGFuZCBSRUFETUUubWQgZm9yIFRyYW5zZm9ybWVycy5qcyB2MyAoIzUpIiwiZGF0ZSI6IjIwMjUt'
        'MDctMjJUMTY6NDI6MjQuMDAwWiJ9LCJzZWN1cml0eUZpbGVTdGF0dXMiOnsic3RhdHVzIjoic2FmZSIsInByb3RlY3RBaVNjYW4i'
        'Onsic3RhdHVzIjoic2FmZSIsIm1lc3NhZ2UiOiJUaGlzIGZpbGUgaGFzIG5vIHNlY3VyaXR5IGZpbmRpbmdzLiIsInJlcG9ydExp'
        'bmsiOiJodHRwczovL2luc2lnaHRzLWRiLnBhbG9hbHRvbmV0d29ya3MuY29tL21vZGVscy9YZW5vdmEvYWxsLU1pbmlMTS1MNi12'
        'Mi83NTFiZmYzNzE4MmQzZjEyMTNmYTA1ZDcxOTZiOTU0ZTIzMGFiYWQ5L2ZpbGVzP2Jsb2ItaWQ9M2MwZWVkNDM0NDk3Y2Y4NGQ1'
        'MTJhOWViMmRlMzdmMWJiYzBhNWQ3OCZ1dG1fc291cmNlPWh1Z2dpbmdmYWNlIn0sImF2U2NhbiI6eyJzdGF0dXMiOiJzYWZlIiwi'
        'bWVzc2FnZSI6Ik5vIHNlY3VyaXR5IGlzc3VlcyBkZXRlY3RlZCIsInJlcG9ydExpbmsiOiJodHRwczovL2ZkdG4uYWkvYWktc3Vw'
        'cGx5LWNoYWluL2h1Z2dpbmctZmFjZT91dG1fc291cmNlPWh1Z2dpbmdmYWNlIn0sInBpY2tsZUltcG9ydFNjYW4iOnsic3RhdHVz'
        'IjoidW5zY2FubmVkIiwicGlja2xlSW1wb3J0cyI6W10sInZlcnNpb24iOiIwLjAuMCJ9LCJ2aXJ1c1RvdGFsU2NhbiI6eyJzdGF0'
        'dXMiOiJzYWZlIiwibWVzc2FnZSI6IjAvNzYgZW5naW5lcyBkZXRlY3QgaXQgYXMgbWFsaWNpb3VzLiIsInJlcG9ydExpbmsiOiJo'
        'dHRwczovL3d3dy52aXJ1c3RvdGFsLmNvbS9ndWkvZmlsZS9hYzBmOTg5MzQ1NjA1NzY5NjUxYTE4YmI3OTZmZGE2MjM1ZDkyMWEz'
        'N2JkNGFjMDY1Y2I1MTc4MWRhNDRkMDc5P3V0bV9zb3VyY2U9aHVnZ2luZ2ZhY2UifSwiakZyb2dTY2FuIjp7InN0YXR1cyI6InVu'
        'c2Nhbm5lZCIsIm1lc3NhZ2UiOiJVbnN1cHBvcnRlZCBtYWNoaW5lLWxlYXJuaW5nIG1vZGVsIn19fSx7InR5cGUiOiJmaWxlIiwi'
        'b2lkIjoiNjM2NzMyNThlNzM5YjRiMTMwMzM0NGRjYTNlNzQzMGRkNTg4MzI2NyIsInNpemUiOjMwMDE4MjU3LCJsZnMiOnsib2lk'
        'IjoiZWIwOGE2NjZjNDYxMDk2MzdlMGI2Y2IwNGY2MDUyYTY4ZWZkNTliYjAyNTJkNGUwNDM4ZDI4ZmI2YjJkODUzZCIsInNpemUi'
        'OjMwMDE4MjU3LCJwb2ludGVyU2l6ZSI6MTMzfSwieGV0SGFzaCI6ImY3YWEwYjY1NDIyNjJjZWU2ODIxOTI4ZTY4YTFlYWY4YzVm'
        'NjBlOGMzYmZiZTJkYWU2MDdkMGJiMGI5YzY0NTkiLCJwYXRoIjoib25ueC9tb2RlbF9xNGYxNi5vbm54IiwibGFzdENvbW1pdCI6'
        'eyJpZCI6Ijc1MWJmZjM3MTgyZDNmMTIxM2ZhMDVkNzE5NmI5NTRlMjMwYWJhZDkiLCJ0aXRsZSI6IkFkZC91cGRhdGUgdGhlIHF1'
        'YW50aXplZCBPTk5YIG1vZGVsIGZpbGVzIGFuZCBSRUFETUUubWQgZm9yIFRyYW5zZm9ybWVycy5qcyB2MyAoIzUpIiwiZGF0ZSI6'
        'IjIwMjUtMDctMjJUMTY6NDI6MjQuMDAwWiJ9LCJzZWN1cml0eUZpbGVTdGF0dXMiOnsic3RhdHVzIjoic2FmZSIsInByb3RlY3RB'
        'aVNjYW4iOnsic3RhdHVzIjoic2FmZSIsIm1lc3NhZ2UiOiJUaGlzIGZpbGUgaGFzIG5vIHNlY3VyaXR5IGZpbmRpbmdzLiIsInJl'
        'cG9ydExpbmsiOiJodHRwczovL2luc2lnaHRzLWRiLnBhbG9hbHRvbmV0d29ya3MuY29tL21vZGVscy9YZW5vdmEvYWxsLU1pbmlM'
        'TS1MNi12Mi83NTFiZmYzNzE4MmQzZjEyMTNmYTA1ZDcxOTZiOTU0ZTIzMGFiYWQ5L2ZpbGVzP2Jsb2ItaWQ9NjM2NzMyNThlNzM5'
        'YjRiMTMwMzM0NGRjYTNlNzQzMGRkNTg4MzI2NyZ1dG1fc291cmNlPWh1Z2dpbmdmYWNlIn0sImF2U2NhbiI6eyJzdGF0dXMiOiJz'
        'YWZlIiwibWVzc2FnZSI6Ik5vIHNlY3VyaXR5IGlzc3VlcyBkZXRlY3RlZCIsInJlcG9ydExpbmsiOiJodHRwczovL2ZkdG4uYWkv'
        'YWktc3VwcGx5LWNoYWluL2h1Z2dpbmctZmFjZT91dG1fc291cmNlPWh1Z2dpbmdmYWNlIn0sInBpY2tsZUltcG9ydFNjYW4iOnsi'
        'c3RhdHVzIjoidW5zY2FubmVkIiwicGlja2xlSW1wb3J0cyI6W10sInZlcnNpb24iOiIwLjAuMCJ9LCJ2aXJ1c1RvdGFsU2NhbiI6'
        'eyJzdGF0dXMiOiJzYWZlIiwibWVzc2FnZSI6IjAvNzYgZW5naW5lcyBkZXRlY3QgaXQgYXMgbWFsaWNpb3VzLiIsInJlcG9ydExp'
        'bmsiOiJodHRwczovL3d3dy52aXJ1c3RvdGFsLmNvbS9ndWkvZmlsZS9lYjA4YTY2NmM0NjEwOTYzN2UwYjZjYjA0ZjYwNTJhNjhl'
        'ZmQ1OWJiMDI1MmQ0ZTA0MzhkMjhmYjZiMmQ4NTNkP3V0bV9zb3VyY2U9aHVnZ2luZ2ZhY2UifSwiakZyb2dTY2FuIjp7InN0YXR1'
        'cyI6InVuc2Nhbm5lZCIsIm1lc3NhZ2UiOiJVbnN1cHBvcnRlZCBtYWNoaW5lLWxlYXJuaW5nIG1vZGVsIn19fSx7InR5cGUiOiJm'
        'aWxlIiwib2lkIjoiYmRiMDJkMTFjNDQ0NjE0OGU5MmE5MjEwYWI0ZDEwMTNiMzQ1MGE3MiIsInNpemUiOjIyOTcyMzcwLCJsZnMi'
        'Onsib2lkIjoiYWZkYjZmMWEwZTQ1YjcxNWQwYmI5YjExNzcyZjAzMmMzOTliYWJkMjNiZmMzMWZlZDFjMTcwYWZjODQ4YmRiMSIs'
        'InNpemUiOjIyOTcyMzcwLCJwb2ludGVyU2l6ZSI6MTMzfSwieGV0SGFzaCI6ImM5NmY1ZjFlMmFlZTY0M2JkODE5MWJiNTIwYTNl'
        'MTc1ZGI3YjA1ODIxNTc5YTAyYTcwYWNkZjMxZTY1NWQxOTQiLCJwYXRoIjoib25ueC9tb2RlbF9xdWFudGl6ZWQub25ueCIsImxh'
        'c3RDb21taXQiOnsiaWQiOiJkYTVmNmVhYzkxYTk1OTYyNjk3MDdlMTVlYzY5NGU1MGUyNWEwZDE0IiwidGl0bGUiOiJVcGxvYWQg'
        'Zm9sZGVyIHVzaW5nIGh1Z2dpbmdmYWNlX2h1YiIsImRhdGUiOiIyMDIzLTA1LTMwVDE1OjMzOjUzLjAwMFoifSwic2VjdXJpdHlG'
        'aWxlU3RhdHVzIjp7InN0YXR1cyI6InNhZmUiLCJwcm90ZWN0QWlTY2FuIjp7InN0YXR1cyI6InVuc2Nhbm5lZCIsInJlcG9ydExp'
        'bmsiOiJodHRwczovL2luc2lnaHRzLWRiLnBhbG9hbHRvbmV0d29ya3MuY29tL21vZGVscy9YZW5vdmEvYWxsLU1pbmlMTS1MNi12'
        'Mi83NTFiZmYzNzE4MmQzZjEyMTNmYTA1ZDcxOTZiOTU0ZTIzMGFiYWQ5L2ZpbGVzP2Jsb2ItaWQ9YmRiMDJkMTFjNDQ0NjE0OGU5'
        'MmE5MjEwYWI0ZDEwMTNiMzQ1MGE3MiZ1dG1fc291cmNlPWh1Z2dpbmdmYWNlIn0sImF2U2NhbiI6eyJzdGF0dXMiOiJzYWZlIiwi'
        'bWVzc2FnZSI6Ik5vIHNlY3VyaXR5IGlzc3VlcyBkZXRlY3RlZCIsInJlcG9ydExpbmsiOiJodHRwczovL2ZkdG4uYWkvYWktc3Vw'
        'cGx5LWNoYWluL2h1Z2dpbmctZmFjZT91dG1fc291cmNlPWh1Z2dpbmdmYWNlIn0sInBpY2tsZUltcG9ydFNjYW4iOnsic3RhdHVz'
        'IjoidW5zY2FubmVkIiwicGlja2xlSW1wb3J0cyI6W10sInZlcnNpb24iOiIwLjAuMCJ9LCJ2aXJ1c1RvdGFsU2NhbiI6eyJzdGF0'
        'dXMiOiJzYWZlIiwibWVzc2FnZSI6IjAvNzQgZW5naW5lcyBkZXRlY3QgaXQgYXMgbWFsaWNpb3VzLiIsInJlcG9ydExpbmsiOiJo'
        'dHRwczovL3d3dy52aXJ1c3RvdGFsLmNvbS9ndWkvZmlsZS9hZmRiNmYxYTBlNDViNzE1ZDBiYjliMTE3NzJmMDMyYzM5OWJhYmQy'
        'M2JmYzMxZmVkMWMxNzBhZmM4NDhiZGIxP3V0bV9zb3VyY2U9aHVnZ2luZ2ZhY2UifSwiakZyb2dTY2FuIjp7InN0YXR1cyI6InVu'
        'c2Nhbm5lZCIsIm1lc3NhZ2UiOiJVbnN1cHBvcnRlZCBtYWNoaW5lLWxlYXJuaW5nIG1vZGVsIn19fSx7InR5cGUiOiJmaWxlIiwi'
        'b2lkIjoiMDE3ZjViNTQwNjNiNTY2MjBlMWI0NWUyYWU1N2U1MWU1ODMyN2ViYiIsInNpemUiOjIyODQ1ODA2LCJsZnMiOnsib2lk'
        'IjoiNTcwOTdmYjI2N2RjZmZiMmE5ZjEyZmJhOTQ1MjAxYzc2YWU5OWI3NjQwZWQxYzYzODljYzllMDM0MWM3MWVlNiIsInNpemUi'
        'OjIyODQ1ODA2LCJwb2ludGVyU2l6ZSI6MTMzfSwieGV0SGFzaCI6IjYxN2E4ZGU2ZmY4NTk3NGFjNmM5OWQ3M2EzYTM1NTU0ZGU4'
        'NGE2YjFmNTg2NDIwZGMxOTJkNTNlZDg5MzA5ODEiLCJwYXRoIjoib25ueC9tb2RlbF91aW50OC5vbm54IiwibGFzdENvbW1pdCI6'
        'eyJpZCI6Ijc1MWJmZjM3MTgyZDNmMTIxM2ZhMDVkNzE5NmI5NTRlMjMwYWJhZDkiLCJ0aXRsZSI6IkFkZC91cGRhdGUgdGhlIHF1'
        'YW50aXplZCBPTk5YIG1vZGVsIGZpbGVzIGFuZCBSRUFETUUubWQgZm9yIFRyYW5zZm9ybWVycy5qcyB2MyAoIzUpIiwiZGF0ZSI6'
        'IjIwMjUtMDctMjJUMTY6NDI6MjQuMDAwWiJ9LCJzZWN1cml0eUZpbGVTdGF0dXMiOnsic3RhdHVzIjoic2FmZSIsInByb3RlY3RB'
        'aVNjYW4iOnsic3RhdHVzIjoic2FmZSIsIm1lc3NhZ2UiOiJUaGlzIGZpbGUgaGFzIG5vIHNlY3VyaXR5IGZpbmRpbmdzLiIsInJl'
        'cG9ydExpbmsiOiJodHRwczovL2luc2lnaHRzLWRiLnBhbG9hbHRvbmV0d29ya3MuY29tL21vZGVscy9YZW5vdmEvYWxsLU1pbmlM'
        'TS1MNi12Mi83NTFiZmYzNzE4MmQzZjEyMTNmYTA1ZDcxOTZiOTU0ZTIzMGFiYWQ5L2ZpbGVzP2Jsb2ItaWQ9MDE3ZjViNTQwNjNi'
        'NTY2MjBlMWI0NWUyYWU1N2U1MWU1ODMyN2ViYiZ1dG1fc291cmNlPWh1Z2dpbmdmYWNlIn0sImF2U2NhbiI6eyJzdGF0dXMiOiJz'
        'YWZlIiwibWVzc2FnZSI6Ik5vIHNlY3VyaXR5IGlzc3VlcyBkZXRlY3RlZCIsInJlcG9ydExpbmsiOiJodHRwczovL2ZkdG4uYWkv'
        'YWktc3VwcGx5LWNoYWluL2h1Z2dpbmctZmFjZT91dG1fc291cmNlPWh1Z2dpbmdmYWNlIn0sInBpY2tsZUltcG9ydFNjYW4iOnsi'
        'c3RhdHVzIjoidW5zY2FubmVkIiwicGlja2xlSW1wb3J0cyI6W10sInZlcnNpb24iOiIwLjAuMCJ9LCJ2aXJ1c1RvdGFsU2NhbiI6'
        'eyJzdGF0dXMiOiJzYWZlIiwibWVzc2FnZSI6IjAvNzYgZW5naW5lcyBkZXRlY3QgaXQgYXMgbWFsaWNpb3VzLiIsInJlcG9ydExp'
        'bmsiOiJodHRwczovL3d3dy52aXJ1c3RvdGFsLmNvbS9ndWkvZmlsZS81NzA5N2ZiMjY3ZGNmZmIyYTlmMTJmYmE5NDUyMDFjNzZh'
        'ZTk5Yjc2NDBlZDFjNjM4OWNjOWUwMzQxYzcxZWU2P3V0bV9zb3VyY2U9aHVnZ2luZ2ZhY2UifSwiakZyb2dTY2FuIjp7InN0YXR1'
        'cyI6InVuc2Nhbm5lZCIsIm1lc3NhZ2UiOiJVbnN1cHBvcnRlZCBtYWNoaW5lLWxlYXJuaW5nIG1vZGVsIn19fV0='
    ),
    "cb3d680149bf9a3209564e1b27ab3bb355b65707": (
        'W3sidHlwZSI6ImZpbGUiLCJvaWQiOiJlMGZkYjM0Yjg1NzM1Zjg0MzMxNmFhMzYwNGM0MzE1ODNhNTNiMTNiIiwic2l6ZSI6OTAz'
        'ODc2MDYsImxmcyI6eyJvaWQiOiI3NTljM2NkMmI3ZmU3ZTkzOTMzYWQyM2M0YzkxODFiNzM5NjQ0MmEyZWQ3NDZlYzdjMWQ0NjE5'
        'MmM0NjljNDZlIiwic2l6ZSI6OTAzODc2MDYsInBvaW50ZXJTaXplIjoxMzN9LCJ4ZXRIYXNoIjoiYjdkOWQ1Y2IxZDMyMWJhNjJm'
        'OTg1Y2IwNGI5YTc3NjBkNjQxYTY2NmJlMzE2ZjYxZjZjYTRiMzdhMDIyMGZkOSIsInBhdGgiOiJvbm54L21vZGVsLm9ubngiLCJs'
        'YXN0Q29tbWl0Ijp7ImlkIjoiMDhhMzA4ZjYyOGJjOWQ2Nzc0Yjc5MjJmMzE5ZWIxYjY1YWZhMWE4MiIsInRpdGxlIjoiVXBsb2Fk'
        'IGZvbGRlciB1c2luZyBodWdnaW5nZmFjZV9odWIiLCJkYXRlIjoiMjAyMy0wNS0yN1QxNTo1NDoxNS4wMDBaIn0sInNlY3VyaXR5'
        'RmlsZVN0YXR1cyI6eyJzdGF0dXMiOiJzYWZlIiwicHJvdGVjdEFpU2NhbiI6eyJzdGF0dXMiOiJzYWZlIiwibWVzc2FnZSI6IlRo'
        'aXMgZmlsZSBoYXMgbm8gc2VjdXJpdHkgZmluZGluZ3MuIiwicmVwb3J0TGluayI6Imh0dHBzOi8vaW5zaWdodHMtZGIucGFsb2Fs'
        'dG9uZXR3b3Jrcy5jb20vbW9kZWxzL1hlbm92YS9hbGwtTWluaUxNLUw2LXYyL2NiM2Q2ODAxNDliZjlhMzIwOTU2NGUxYjI3YWIz'
        'YmIzNTViNjU3MDcvZmlsZXM/YmxvYi1pZD1lMGZkYjM0Yjg1NzM1Zjg0MzMxNmFhMzYwNGM0MzE1ODNhNTNiMTNiJnV0bV9zb3Vy'
        'Y2U9aHVnZ2luZ2ZhY2UifSwiYXZTY2FuIjp7InN0YXR1cyI6InNhZmUiLCJtZXNzYWdlIjoiTm8gc2VjdXJpdHkgaXNzdWVzIGRl'
        'dGVjdGVkIiwicmVwb3J0TGluayI6Imh0dHBzOi8vZmR0bi5haS9haS1zdXBwbHktY2hhaW4vaHVnZ2luZy1mYWNlP3V0bV9zb3Vy'
        'Y2U9aHVnZ2luZ2ZhY2UifSwicGlja2xlSW1wb3J0U2NhbiI6eyJzdGF0dXMiOiJ1bnNjYW5uZWQiLCJwaWNrbGVJbXBvcnRzIjpb'
        'XSwidmVyc2lvbiI6IjAuMC4wIn0sInZpcnVzVG90YWxTY2FuIjp7InN0YXR1cyI6InNhZmUiLCJtZXNzYWdlIjoiMC83NiBlbmdp'
        'bmVzIGRldGVjdCBpdCBhcyBtYWxpY2lvdXMuIiwicmVwb3J0TGluayI6Imh0dHBzOi8vd3d3LnZpcnVzdG90YWwuY29tL2d1aS9m'
        'aWxlLzc1OWMzY2QyYjdmZTdlOTM5MzNhZDIzYzRjOTE4MWI3Mzk2NDQyYTJlZDc0NmVjN2MxZDQ2MTkyYzQ2OWM0NmU/dXRtX3Nv'
        'dXJjZT1odWdnaW5nZmFjZSJ9LCJqRnJvZ1NjYW4iOnsic3RhdHVzIjoidW5zY2FubmVkIiwibWVzc2FnZSI6IlVuc3VwcG9ydGVk'
        'IG1hY2hpbmUtbGVhcm5pbmcgbW9kZWwifX19LHsidHlwZSI6ImZpbGUiLCJvaWQiOiJmYWQ2YjcxNGI5MDNiNTE1NzEwOGUwYmZh'
        'NTE1NDFjZmEwMTZlYTJlIiwic2l6ZSI6NDUyOTc4MjUsImxmcyI6eyJvaWQiOiIyY2RiNWU1ODI5MTgxM2I2ZDZlMjQ4ZWQ2OTAx'
        'MDEwMDI0NjgyMWEzNjdmYTE3YjFiODFhZTk0ODM3NDQ1MzNkIiwic2l6ZSI6NDUyOTc4MjUsInBvaW50ZXJTaXplIjoxMzN9LCJ4'
        'ZXRIYXNoIjoiYTljMmQ5ZmExOTQ0YTNhYWFkYjMzMWY3YzlmOWY3ZWQwYmExN2UxNWJlMDg2MDc3N2Q2NWFlMjA1NjAyMjhjZCIs'
        'InBhdGgiOiJvbm54L21vZGVsX2ZwMTYub25ueCIsImxhc3RDb21taXQiOnsiaWQiOiJiOTNjNTg4ZDI2ODJiYzJjM2NlZDBmYWU4'
        'YTUwZjNmNDgwMDQxODVhIiwidGl0bGUiOiJBZGQgZnAxNiBPTk5YIHdlaWdodHMgKCMxKSIsImRhdGUiOiIyMDI0LTAzLTEyVDAw'
        'OjQwOjQzLjAwMFoifSwic2VjdXJpdHlGaWxlU3RhdHVzIjp7InN0YXR1cyI6InNhZmUiLCJwcm90ZWN0QWlTY2FuIjp7InN0YXR1'
        'cyI6InNhZmUiLCJtZXNzYWdlIjoiVGhpcyBmaWxlIGhhcyBubyBzZWN1cml0eSBmaW5kaW5ncy4iLCJyZXBvcnRMaW5rIjoiaHR0'
        'cHM6Ly9pbnNpZ2h0cy1kYi5wYWxvYWx0b25ldHdvcmtzLmNvbS9tb2RlbHMvWGVub3ZhL2FsbC1NaW5pTE0tTDYtdjIvY2IzZDY4'
        'MDE0OWJmOWEzMjA5NTY0ZTFiMjdhYjNiYjM1NWI2NTcwNy9maWxlcz9ibG9iLWlkPWZhZDZiNzE0YjkwM2I1MTU3MTA4ZTBiZmE1'
        'MTU0MWNmYTAxNmVhMmUmdXRtX3NvdXJjZT1odWdnaW5nZmFjZSJ9LCJhdlNjYW4iOnsic3RhdHVzIjoic2FmZSIsIm1lc3NhZ2Ui'
        'OiJObyBzZWN1cml0eSBpc3N1ZXMgZGV0ZWN0ZWQiLCJyZXBvcnRMaW5rIjoiaHR0cHM6Ly9mZHRuLmFpL2FpLXN1cHBseS1jaGFp'
        'bi9odWdnaW5nLWZhY2U/dXRtX3NvdXJjZT1odWdnaW5nZmFjZSJ9LCJwaWNrbGVJbXBvcnRTY2FuIjp7InN0YXR1cyI6InVuc2Nh'
        'bm5lZCIsInBpY2tsZUltcG9ydHMiOltdLCJ2ZXJzaW9uIjoiMC4wLjAifSwidmlydXNUb3RhbFNjYW4iOnsic3RhdHVzIjoic2Fm'
        'ZSIsIm1lc3NhZ2UiOiIwLzc2IGVuZ2luZXMgZGV0ZWN0IGl0IGFzIG1hbGljaW91cy4iLCJyZXBvcnRMaW5rIjoiaHR0cHM6Ly93'
        'd3cudmlydXN0b3RhbC5jb20vZ3VpL2ZpbGUvMmNkYjVlNTgyOTE4MTNiNmQ2ZTI0OGVkNjkwMTAxMDAyNDY4MjFhMzY3ZmExN2Ix'
        'YjgxYWU5NDgzNzQ0NTMzZD91dG1fc291cmNlPWh1Z2dpbmdmYWNlIn0sImpGcm9nU2NhbiI6eyJzdGF0dXMiOiJ1bnNjYW5uZWQi'
        'LCJtZXNzYWdlIjoiVW5zdXBwb3J0ZWQgbWFjaGluZS1sZWFybmluZyBtb2RlbCJ9fX0seyJ0eXBlIjoiZmlsZSIsIm9pZCI6ImJk'
        'YjAyZDExYzQ0NDYxNDhlOTJhOTIxMGFiNGQxMDEzYjM0NTBhNzIiLCJzaXplIjoyMjk3MjM3MCwibGZzIjp7Im9pZCI6ImFmZGI2'
        'ZjFhMGU0NWI3MTVkMGJiOWIxMTc3MmYwMzJjMzk5YmFiZDIzYmZjMzFmZWQxYzE3MGFmYzg0OGJkYjEiLCJzaXplIjoyMjk3MjM3'
        'MCwicG9pbnRlclNpemUiOjEzM30sInhldEhhc2giOiJjOTZmNWYxZTJhZWU2NDNiZDgxOTFiYjUyMGEzZTE3NWRiN2IwNTgyMTU3'
        'OWEwMmE3MGFjZGYzMWU2NTVkMTk0IiwicGF0aCI6Im9ubngvbW9kZWxfaW50OC5vbm54IiwibGFzdENvbW1pdCI6eyJpZCI6ImNi'
        'M2Q2ODAxNDliZjlhMzIwOTU2NGUxYjI3YWIzYmIzNTViNjU3MDciLCJ0aXRsZSI6IlJlbmFtZSBtb2RlbF9pbnQ4Lm9ubnggdG8g'
        'b25ueC9tb2RlbF9pbnQ4Lm9ubngiLCJkYXRlIjoiMjAyNC0wMy0xMlQwMzoxMTowOC4wMDBaIn0sInNlY3VyaXR5RmlsZVN0YXR1'
        'cyI6eyJzdGF0dXMiOiJzYWZlIiwicHJvdGVjdEFpU2NhbiI6eyJzdGF0dXMiOiJ1bnNjYW5uZWQiLCJyZXBvcnRMaW5rIjoiaHR0'
        'cHM6Ly9pbnNpZ2h0cy1kYi5wYWxvYWx0b25ldHdvcmtzLmNvbS9tb2RlbHMvWGVub3ZhL2FsbC1NaW5pTE0tTDYtdjIvY2IzZDY4'
        'MDE0OWJmOWEzMjA5NTY0ZTFiMjdhYjNiYjM1NWI2NTcwNy9maWxlcz9ibG9iLWlkPWJkYjAyZDExYzQ0NDYxNDhlOTJhOTIxMGFi'
        'NGQxMDEzYjM0NTBhNzImdXRtX3NvdXJjZT1odWdnaW5nZmFjZSJ9LCJhdlNjYW4iOnsic3RhdHVzIjoic2FmZSIsIm1lc3NhZ2Ui'
        'OiJObyBzZWN1cml0eSBpc3N1ZXMgZGV0ZWN0ZWQiLCJyZXBvcnRMaW5rIjoiaHR0cHM6Ly9mZHRuLmFpL2FpLXN1cHBseS1jaGFp'
        'bi9odWdnaW5nLWZhY2U/dXRtX3NvdXJjZT1odWdnaW5nZmFjZSJ9LCJwaWNrbGVJbXBvcnRTY2FuIjp7InN0YXR1cyI6InVuc2Nh'
        'bm5lZCIsInBpY2tsZUltcG9ydHMiOltdLCJ2ZXJzaW9uIjoiMC4wLjAifSwidmlydXNUb3RhbFNjYW4iOnsic3RhdHVzIjoic2Fm'
        'ZSIsIm1lc3NhZ2UiOiIwLzc0IGVuZ2luZXMgZGV0ZWN0IGl0IGFzIG1hbGljaW91cy4iLCJyZXBvcnRMaW5rIjoiaHR0cHM6Ly93'
        'd3cudmlydXN0b3RhbC5jb20vZ3VpL2ZpbGUvYWZkYjZmMWEwZTQ1YjcxNWQwYmI5YjExNzcyZjAzMmMzOTliYWJkMjNiZmMzMWZl'
        'ZDFjMTcwYWZjODQ4YmRiMT91dG1fc291cmNlPWh1Z2dpbmdmYWNlIn0sImpGcm9nU2NhbiI6eyJzdGF0dXMiOiJ1bnNjYW5uZWQi'
        'LCJtZXNzYWdlIjoiVW5zdXBwb3J0ZWQgbWFjaGluZS1sZWFybmluZyBtb2RlbCJ9fX0seyJ0eXBlIjoiZmlsZSIsIm9pZCI6ImJk'
        'YjAyZDExYzQ0NDYxNDhlOTJhOTIxMGFiNGQxMDEzYjM0NTBhNzIiLCJzaXplIjoyMjk3MjM3MCwibGZzIjp7Im9pZCI6ImFmZGI2'
        'ZjFhMGU0NWI3MTVkMGJiOWIxMTc3MmYwMzJjMzk5YmFiZDIzYmZjMzFmZWQxYzE3MGFmYzg0OGJkYjEiLCJzaXplIjoyMjk3MjM3'
        'MCwicG9pbnRlclNpemUiOjEzM30sInhldEhhc2giOiJjOTZmNWYxZTJhZWU2NDNiZDgxOTFiYjUyMGEzZTE3NWRiN2IwNTgyMTU3'
        'OWEwMmE3MGFjZGYzMWU2NTVkMTk0IiwicGF0aCI6Im9ubngvbW9kZWxfcXVhbnRpemVkLm9ubngiLCJsYXN0Q29tbWl0Ijp7Imlk'
        'IjoiZGE1ZjZlYWM5MWE5NTk2MjY5NzA3ZTE1ZWM2OTRlNTBlMjVhMGQxNCIsInRpdGxlIjoiVXBsb2FkIGZvbGRlciB1c2luZyBo'
        'dWdnaW5nZmFjZV9odWIiLCJkYXRlIjoiMjAyMy0wNS0zMFQxNTozMzo1My4wMDBaIn0sInNlY3VyaXR5RmlsZVN0YXR1cyI6eyJz'
        'dGF0dXMiOiJzYWZlIiwicHJvdGVjdEFpU2NhbiI6eyJzdGF0dXMiOiJ1bnNjYW5uZWQiLCJyZXBvcnRMaW5rIjoiaHR0cHM6Ly9p'
        'bnNpZ2h0cy1kYi5wYWxvYWx0b25ldHdvcmtzLmNvbS9tb2RlbHMvWGVub3ZhL2FsbC1NaW5pTE0tTDYtdjIvY2IzZDY4MDE0OWJm'
        'OWEzMjA5NTY0ZTFiMjdhYjNiYjM1NWI2NTcwNy9maWxlcz9ibG9iLWlkPWJkYjAyZDExYzQ0NDYxNDhlOTJhOTIxMGFiNGQxMDEz'
        'YjM0NTBhNzImdXRtX3NvdXJjZT1odWdnaW5nZmFjZSJ9LCJhdlNjYW4iOnsic3RhdHVzIjoic2FmZSIsIm1lc3NhZ2UiOiJObyBz'
        'ZWN1cml0eSBpc3N1ZXMgZGV0ZWN0ZWQiLCJyZXBvcnRMaW5rIjoiaHR0cHM6Ly9mZHRuLmFpL2FpLXN1cHBseS1jaGFpbi9odWdn'
        'aW5nLWZhY2U/dXRtX3NvdXJjZT1odWdnaW5nZmFjZSJ9LCJwaWNrbGVJbXBvcnRTY2FuIjp7InN0YXR1cyI6InVuc2Nhbm5lZCIs'
        'InBpY2tsZUltcG9ydHMiOltdLCJ2ZXJzaW9uIjoiMC4wLjAifSwidmlydXNUb3RhbFNjYW4iOnsic3RhdHVzIjoic2FmZSIsIm1l'
        'c3NhZ2UiOiIwLzc0IGVuZ2luZXMgZGV0ZWN0IGl0IGFzIG1hbGljaW91cy4iLCJyZXBvcnRMaW5rIjoiaHR0cHM6Ly93d3cudmly'
        'dXN0b3RhbC5jb20vZ3VpL2ZpbGUvYWZkYjZmMWEwZTQ1YjcxNWQwYmI5YjExNzcyZjAzMmMzOTliYWJkMjNiZmMzMWZlZDFjMTcw'
        'YWZjODQ4YmRiMT91dG1fc291cmNlPWh1Z2dpbmdmYWNlIn0sImpGcm9nU2NhbiI6eyJzdGF0dXMiOiJ1bnNjYW5uZWQiLCJtZXNz'
        'YWdlIjoiVW5zdXBwb3J0ZWQgbWFjaGluZS1sZWFybmluZyBtb2RlbCJ9fX1d'
    ),
 }
EXPECTED={
"751bff37182d3f1213fa05d7196b954e230abad9":("998ceab2e6e612038392e8fda9b5192bc3eb513af2722d61f4d6c75f0e829b13","3ccc70394246357bf103efada188dca6986887541a800e679f1d185fcca62777"),
"cb3d680149bf9a3209564e1b27ab3bb355b65707":("faa330de674439db844c1b5089308ea5c6ef160b4d67671e66f68183f4522a1f","618413dc8547c246ce7812d2c885fbdb464b24d4242a6611fed07bbbb4b6c062")}
ORIGINAL_MANIFEST="7e9f3702b43b3e960b6527311610e02d296cf914d7a02c9b04272ed13f96200d"
FAILED_MANIFEST="3dff6378d0fc2ec3c5af4a2ee98c192f24fa35be3543254e971d34c78dbbc4bb"
def require(v,label):
    if not v:raise RuntimeError(label)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def authenticate_diagnostic(archive):
    require(archive.stat().st_size==19966 and digest(archive)=="b2e549d476f72053229def4054b4eec1924db67667cd88a2bdadd9822ccc6ac5","exact actual fresh diagnostic original")
    with zipfile.ZipFile(archive) as z:
        names=set(z.namelist())
        require(len(names)==len(z.namelist())==10 and z.testzip() is None,"diagnostic CRC")
        seen=set()
        for line in z.read("SHA256SUMS").decode().splitlines():
            h,n=line.split(maxsplit=1);n=n.removeprefix("./")
            require(n not in seen and sha(z.read(n))==h,"diagnostic internal integrity");seen.add(n)
        require(seen==names-{"SHA256SUMS"},"diagnostic complete manifest")
        report=json.loads(z.read("field-differences.json"))
        require(report["diagnostic_only"] is True and report["formal_repair"] is False and report["current_security_scan"] is False and report["raw_preserved"] is True,"diagnostic scope")
        require(set(r["revision"] for r in report["revisions"])==set(EXPECTED) and len(report["revisions"])==2,"diagnostic revisions")
        result={}
        for r in report["revisions"]:
            rev=r["revision"]; raw=z.read(rev+"-fresh-onnx-tree.json")
            old=base64.b64decode(HISTORICAL[rev],validate=True)
            require(old==z.read(rev+"-historical-onnx-tree.json") and sha(old)==EXPECTED[rev][0],"diagnostic historical input")
            require(raw==z.read(rev+"-previous-onnx-tree.json") and sha(raw)==r["fresh_sha256"]==r["previous_sha256"],"actual diagnostic independently repeated prior response")
            require(r["previous_to_fresh"]==[] and r["raw_fresh_equal_historical"] is False,"diagnostic actual response condition")
            result[rev]=raw
        run=json.loads(z.read("joint-run.json")); job=json.loads(z.read("joint-job.json"))
        require(run["id"]==50070779359 and run["status"]=="completed" and run["conclusion"]=="failure" and run["head_sha"]=="73f44c974d6e8a81a247c99c3501017901bd0715","diagnostic bound failed joint run")
        require(job["id"]==154365409858 and job["run_id"]==50070779359 and job["conclusion"]=="failure" and [s["number"] for s in job["steps"] if s["conclusion"]=="failure"]==[61],"diagnostic bound failed joint step")
    return result

def field_differences(a,b,path=()):
    if type(a) is not type(b):
        return [{"path":list(path),"change":"type","before":a,"after":b}]
    if isinstance(a,dict):
        result=[]
        for k in sorted(a.keys()|b.keys()):
            p=path+(k,)
            if k not in a:result.append({"path":list(p),"change":"added","after":b[k]})
            elif k not in b:result.append({"path":list(p),"change":"removed","before":a[k]})
            else:result.extend(field_differences(a[k],b[k],p))
        return result
    if isinstance(a,list):
        result=[]
        for i in range(max(len(a),len(b))):
            p=path+(str(i),)
            if i>=len(a):result.append({"path":list(p),"change":"added","after":b[i]})
            elif i>=len(b):result.append({"path":list(p),"change":"removed","before":a[i]})
            else: result.extend(field_differences(a[i],b[i],p))
        return result
    return [{"path":list(path),"change":"value","before":a,"after":b}] if a!=b else []

def live_response_mode(old,new,diagnostic):
    # The exact historical response needs no restoration. Otherwise only the
    # independently observed, byte-exact diagnostic response is admissible.
    # No semantic normalization, unknown dynamic values, or ignored fields.
    if new==old:return "exact_historical_raw"
    require(new==diagnostic,"unknown live public raw response; retain original evidence and stop")
    a,b=json.loads(old),json.loads(new)
    require(isinstance(a,list) and isinstance(b,list) and len(a)==len(b),"exact public API entry count")
    diffs=field_differences(a,b)
    require(diffs and all(len(d["path"])==3 and d["path"][1:]==["securityFileStatus","jFrogScan"] and d["change"]=="removed" for d in diffs),"only exact observed jFrogScan omissions permitted")
    return "exact_observed_diagnostic_raw"

def restore(fresh,priorzip,priorzip2,diagnosticzip,out,proof):
    diagnostic=authenticate_diagnostic(diagnosticzip)

    require(priorzip.stat().st_size==1354 and digest(priorzip)=="d2ebfad52a076af10e84e236253ab9e10fe62cafefc7fade2e362c987e9d221c","exact actual failed recovery original")
    with zipfile.ZipFile(priorzip) as z:
        require(set(z.namelist())=={"SHA256SUMS","actual-manifest.sha256"} and len(z.namelist())==2 and z.testzip() is None,"original ZIP CRC")
        failed=z.read("actual-manifest.sha256")
        require(sha(failed)==FAILED_MANIFEST and z.read("SHA256SUMS").decode()==FAILED_MANIFEST+"  ./actual-manifest.sha256\n","prior actual manifest integrity")
    require(priorzip2.stat().st_size==4766 and digest(priorzip2)=="97f082d7937582f2887ee2ca99b661c6b3c029223e43ab56eda2b3b5fb6e19b3","exact second actual failed recovery original")
    with zipfile.ZipFile(priorzip2) as z:
        names=set(z.namelist());require(len(names)==len(z.namelist())==4 and z.testzip() is None,"second CRC gate")
        seen=set()
        for line in z.read("SHA256SUMS").decode().splitlines():
            h,n=line.split(maxsplit=1);n=n.removeprefix("./");require(n not in seen and sha(z.read(n))==h,"second original internal integrity");seen.add(n)
        require(seen==names-{"SHA256SUMS"},"second complete original manifest")
        failed2=z.read("fresh-manifest.sha256")
        require(sha(failed2)=="8b2e9ec64cfa7f2ca44cee1608184c0affc30541bb0f78393a7e4534fe4d619a","exact second fresh manifest")
        second_snapshots={rev:z.read(rev+"-fresh-onnx-tree.json") for rev in EXPECTED}
    manifest=(fresh/"SHA256SUMS").read_bytes()
    def manifest_rows(raw):
        return {n.removeprefix("./"):h for h,n in (line.split(maxsplit=1) for line in raw.decode().splitlines())}
    previous,previous2=manifest_rows(failed),manifest_rows(failed2)
    dynamic={"provenance/"+rev+"/onnx-tree.json" for rev in EXPECTED}
    require(len(previous)==len(previous2)==28 and set(previous)==set(previous2) and all(previous[k]==previous2[k] for k in previous if k not in dynamic),"actual 26 stable input hashes equal across both failures")
    entries={}
    for line in manifest.decode().splitlines():
        h,name=line.split(maxsplit=1);name=name.removeprefix("./");q=pathlib.PurePosixPath(name)
        require(not q.is_absolute() and ".." not in q.parts and name not in entries,"safe exact manifest path");entries[name]=h
        require(digest(fresh/name)==h,"actual fresh independent input "+name)
    require(len(entries)==28 and {p.relative_to(fresh).as_posix() for p in fresh.rglob("*") if p.is_file()}==set(entries)|{"SHA256SUMS"},"exact complete fresh input set")
    require(set(entries)==set(previous) and all(entries[name]==previous[name] for name in entries if name not in dynamic),"actual all 26 stable bytes still exact")
    # Preserve both complete live bodies and all differences before any dynamic gate.
    report=[]
    for rev,(old_hash,_) in EXPECTED.items():
        name="provenance/"+rev+"/onnx-tree.json"
        old=base64.b64decode(HISTORICAL[rev],validate=True)
        require(sha(old)==old_hash,"exact historical bytes")
        new=(fresh/name).read_bytes()
        (proof/(rev+"-fresh-onnx-tree.json")).write_bytes(new)
        (proof/(rev+"-historical-onnx-tree.json")).write_bytes(old)
        report.append({"revision":rev,"historical_sha256":sha(old),"fresh_sha256":sha(new),"diagnostic_sha256":sha(diagnostic[rev]),"historical_to_fresh":field_differences(json.loads(old),json.loads(new)),"diagnostic_to_fresh":field_differences(json.loads(diagnostic[rev]),json.loads(new))})
    (proof/"live-field-differences.json").write_text(json.dumps({"diagnostic_only":True,"formal_repair":False,"revisions":report},sort_keys=True,indent=2)+"\n")
    # Verify both actual live API responses and keep their original raw bytes.
    expected_paths=set()
    actual_restoration_paths=set()
    snapshots={}
    deltas=[]
    for rev,(old_hash,new_hash) in EXPECTED.items():
        name="provenance/"+rev+"/onnx-tree.json";expected_paths.add(name)
        old=base64.b64decode(HISTORICAL[rev],validate=True)
        new=(fresh/name).read_bytes()
        require(sha(old)==old_hash and previous[name]==new_hash and sha(new)==entries[name] and sha(second_snapshots[rev])==previous2[name],"exact historical/current and two actual failed raw API byte hashes")
        a,b=json.loads(old),json.loads(new)
        require(isinstance(a,list) and isinstance(b,list) and len(a)==len(b),"exact public API entry count")
        diffs=[]
        def walk(a,b,p=()):
            if isinstance(a,dict):
                require(isinstance(b,dict),"raw type changed "+str(p))
                for k in sorted(a.keys()|b.keys()):
                    if k not in a or k not in b:
                        diffs.append(list(p+(k,)))
                    else:walk(a[k],b[k],p+(k,))
            elif isinstance(a,list):
                if not isinstance(b,list) or len(a)!=len(b):diffs.append(list(p))
                else:
                    for i,(x,y) in enumerate(zip(a,b)):walk(x,y,p+(str(i),))
            elif a!=b:diffs.append(list(p))
        second=json.loads(second_snapshots[rev]);require(len(a)==len(second),"second actual public API entry count")
        walk(a,second)
        require(diffs and all(len(d)==3 and d[1:]==["securityFileStatus","jFrogScan"] and "jFrogScan" not in second[int(d[0])]["securityFileStatus"] for d in diffs),"second actual drift must be only historical jFrogScan field omission")
        diffs.clear()
        walk(a,b)
        require(diagnostic[rev]==second_snapshots[rev],"fresh diagnostic original matches independently archived observed response")
        mode=live_response_mode(old,new,diagnostic[rev])
        if mode=="exact_historical_raw":
            require(not diffs,"exact historical bytes must have no changed fields")
        else:
            require(diffs and all(len(d)==3 and d[1:]==["securityFileStatus","jFrogScan"] and "jFrogScan" not in b[int(d[0])]["securityFileStatus"] for d in diffs),"unexplained fresh public metadata drift; only observed jFrogScan omission is permitted for historical restoration")
            actual_restoration_paths.add(name)

        snapshots[name]=old
        deltas.append({"revision":rev,"historical_sha256":old_hash,"fresh_sha256":sha(new),"previous_failed_sha256":new_hash,"second_failed_sha256":previous2[name],"actual_changed_json_paths":diffs,"live_response_mode":mode,"diagnostic_sha256":sha(diagnostic[rev]),"other_fields_exact":True})
        (proof/(rev+"-fresh-onnx-tree.json")).write_bytes(new)
    require(len(expected_paths)==2,"exact two historical public API responses")
    shutil.copytree(fresh,out)
    for name,old in snapshots.items():(out/name).write_bytes(old)
    restored=b"".join((digest(out/name)+"  ./"+name+"\n").encode() for name in sorted(entries))
    require(sha(restored)==ORIGINAL_MANIFEST,"complete original manifest raw byte gate")
    require({name for name,h in entries.items() if digest(out/name)!=h}==actual_restoration_paths and actual_restoration_paths<=expected_paths,"only actual differing authenticated historical public metadata snapshots restored")
    (out/"SHA256SUMS").write_bytes(restored)
    (proof/"fresh-manifest.sha256").write_bytes(manifest)
    (proof/"actual-manifest.sha256").write_bytes(restored)
    (proof/"historical-provenance-verdict.json").write_text(json.dumps({"actual_fresh_files_verified":28,"actual_fresh_matching_original_files":28-len(actual_restoration_paths),"both_actual_failed_archives_authenticated":True,"historical_public_api_snapshots_authenticated":2,"historical_public_api_snapshots_restored":len(actual_restoration_paths),"exact_diagnostic_original_authenticated":True,"actual_delta":deltas,"complete_original_manifest_hash_exact":True,"fresh_live_metadata_preserved":True,"historical_status_not_current_security_scan":True,"private_model_or_source_payload_republished":False,"formal_repair":False},sort_keys=True,indent=2)+"\n")
if __name__=="__main__":
    restore(*map(pathlib.Path,sys.argv[1:]))
