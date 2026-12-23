# Schedule and retry plan

| Source | How often | Why |
|---|---|---|
| Open-Meteo | Every night until all files are saved, then once a year | The free daily limit does not cover all cities in one day |
| GeoNames | Once a year | Population and names change slowly |
| Wikipedia | Once a year | One page, saved with its date |

**Linux (cron), every day at 02:30:**

```
30 2 * * * cd /path/to/team_XX_arab_cities && python src/pipeline.py --download
```

**Windows (Task Scheduler), every day at 02:30:**

```
schtasks /create /tn "ArabCities" /sc daily /st 02:30 /tr "cmd /c cd /d C:\path\to\team_XX_arab_cities && python src\pipeline.py --download"
```

**Retry plan**

1. A failed request is tried 3 times, with a longer wait after each failure.
2. If the minute or hour limit is reached, the program waits and continues.
3. If the daily limit is reached, the download stops and the pipeline continues with the saved files. The next run continues from the first city that has no file.
4. Saved files are never downloaded again. To refresh a source, move its old file out of `data/raw` first and remove its line from the manifest.
