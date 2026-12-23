The examples in this folder work on the latest version of discum. The GitHub version is always up to date. So, if you installed through pypi and get Attribute Errors, then the solution is most likely to reinstall discum from github.

## Check two independent sessions

From the root of this repository, install the checkout and run the example. The PowerShell commands below use masked input (PowerShell 7.2+).

```powershell
python -m pip install -e .
$env:DISCUM_TOKEN_1 = Read-Host -MaskInput 'First account token'
$env:DISCUM_TOKEN_2 = Read-Host -MaskInput 'Second account token'
python examples/two_clients.py
Remove-Item Env:DISCUM_TOKEN_1, Env:DISCUM_TOKEN_2
```

The example waits for both Gateway READY events, checks that the account IDs differ, prints their last four digits and closes both connections. Each Client has its own HTTP session and Gateway cache. The default READY timeout is 45 seconds.
