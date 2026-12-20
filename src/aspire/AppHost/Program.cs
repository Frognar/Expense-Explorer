IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(args);

IResourceBuilder<PostgresDatabaseResource> db = builder
    .AddPostgres("postgres")
    .WithLifetime(ContainerLifetime.Persistent)
    .WithDataVolume()
    .AddDatabase("expense-explorer");

builder.AddProject<Projects.ExpenseExplorer_Api>("expense-explorer-api")
    .WithReference(db)
    .WaitFor(db)
    // Reading receipt photos needs a Claude API key: set ANTHROPIC_API_KEY before starting the AppHost.
    .WithEnvironment("ANTHROPIC_API_KEY", Environment.GetEnvironmentVariable("ANTHROPIC_API_KEY") ?? "")
    .WithExternalHttpEndpoints();

await builder.Build().RunAsync();
