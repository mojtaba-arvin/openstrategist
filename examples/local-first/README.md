# Local-first example

Use the local-first guide at ../../docs/local-first.md to create a project from your own explicitly selected GitHub repository. The CLI writes a local collector mapping and project configuration; no credential is stored in this example.

~~~sh
openstrategist init \
  --project-id project-example-service \
  --name "Example Service" \
  --objective "Improve a declared project outcome using traceable evidence." \
  --repository owner/example-service
~~~

Then run openstrategist collect, openstrategist validate, and openstrategist run as documented. Replace the example locator with a repository you are authorized to read. Repository activity alone is not evidence of product or customer outcomes.
