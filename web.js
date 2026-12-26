var express = require('express');

var app = express.createServer(express.logger());

app.get('/', function(request, response) {
  var fs = require('fs');
  var buffer = fs.readFileSync('index.html');
  response.send(buffer.toString());
});

// The port to listen on: whatever the environment names, or 8080 when it names
// nothing. It is a function so it can be asked without starting a server, which
// is what the test does.
var chosenPort = function(env) {
  return env.PORT || 8080;
};

var start = function(port, whenListening) {
  var server = app.listen(port, function() {
    console.log("Listening on " + port);
    if (whenListening) whenListening(server);
  });
  // Stop cleanly when asked to, so a process that started this server can end it
  // without leaving the port behind.
  process.on('SIGTERM', function() {
    server.close();
  });
  return server;
};

if (require.main === module) {
  start(chosenPort(process.env));
}

module.exports = { chosenPort: chosenPort, start: start, app: app };
