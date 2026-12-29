using System.Globalization;
using System.Text.Json;
using Npgsql;

var password = Environment.GetEnvironmentVariable("LAB_READER")
    ?? throw new InvalidOperationException("LAB_READER is required");
var connection = new NpgsqlConnectionStringBuilder
{
    Host = "127.0.0.1", Port = 55439, Database = "qp_lab",
    Username = "qp_reader", Password = password,
    ApplicationName = "QueryPriority.Lab", Timeout = 5, CommandTimeout = 10,
    Pooling = false
};
await using var db = new NpgsqlConnection(connection.ConnectionString);
await db.OpenAsync();

async Task<(DateTime reset, long dealloc)> State()
{
    await using var cmd = new NpgsqlCommand(
        "SELECT stats_reset, dealloc FROM pg_stat_statements_info", db);
    await using var row = await cmd.ExecuteReaderAsync();
    if (!await row.ReadAsync()) throw new InvalidDataException("missing statistics");
    return (row.GetDateTime(0), row.GetInt64(1));
}

var start = DateTimeOffset.UtcNow;
var before = await State();
var rows = new SortedDictionary<string, object[]>();
var scope = "";
const string sql = """
    SELECT s.dbid, s.userid, s.queryid, s.stats_since,
           s.calls, s.total_exec_time, pg_postmaster_start_time()
    FROM pg_stat_statements AS s
    JOIN pg_database AS d ON d.oid = s.dbid
    JOIN pg_roles AS r ON r.oid = s.userid
    WHERE d.datname = current_database()
      AND r.rolname = 'qp_app' AND s.toplevel
    """;
await using (var command = new NpgsqlCommand(sql, db))
await using (var reader = await command.ExecuteReaderAsync())
{
    while (await reader.ReadAsync())
    {
        if (reader.IsDBNull(2)) throw new InvalidDataException("hidden queryid");
        var id = reader.GetInt64(2).ToString(CultureInfo.InvariantCulture);
        scope = $"lab/{db.PostgreSqlVersion}/{reader.GetFieldValue<uint>(0)}/" +
                $"{reader.GetFieldValue<uint>(1)}/top/{reader.GetDateTime(6):O}";
        rows.Add(id, [reader.GetDateTime(3), reader.GetInt64(4), reader.GetDouble(5)]);
    }
}
var after = await State();
if (before != after || rows.Count == 0)
    throw new InvalidDataException("unstable or empty snapshot");
Console.WriteLine(JsonSerializer.Serialize(new {
    t = start.ToUnixTimeMilliseconds() / 1000.0,
    complete = true, scope, reset = before.reset, before.dealloc, rows,
    elapsed_ms = (DateTimeOffset.UtcNow - start).TotalMilliseconds
}));
