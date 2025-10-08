const express = require('express');
const http = require('http');
const socketIo = require('socket.io');
const cors = require('cors');

const app = express();
const server = http.createServer(app);

const io = socketIo(server, {
  cors: {
    origin: ["http://localhost:4200", "http://localhost:8080"],
    methods: ["GET", "POST"],
    credentials: true
  }
});

app.use(cors());
app.use(express.json());

// Store connected users
const connectedUsers = new Map();

io.on('connection', (socket) => {
  console.log('User connected:', socket.id);
  
  // Handle user identification
  socket.on('identify', (data) => {
    const { userId } = data;
    connectedUsers.set(socket.id, { userId, socketId: socket.id });
    socket.join(`user-${userId}`);
    console.log(`User ${userId} identified with socket ${socket.id}`);
  });

  // Handle joining rooms
  socket.on('join-room', (data) => {
    const { roomId } = data;
    socket.join(roomId);
    socket.to(roomId).emit('user-joined', {
      socketId: socket.id,
      timestamp: new Date()
    });
    console.log(`Socket ${socket.id} joined room ${roomId}`);
  });

  // Handle leaving rooms
  socket.on('leave-room', (data) => {
    const { roomId } = data;
    socket.leave(roomId);
    socket.to(roomId).emit('user-left', {
      socketId: socket.id,
      timestamp: new Date()
    });
    console.log(`Socket ${socket.id} left room ${roomId}`);
  });

  // Handle messages
  socket.on('send-message', (data) => {
    const { roomId, message, userId } = data;
    io.to(roomId).emit('message', {
      id: Date.now(),
      message,
      userId,
      timestamp: new Date()
    });
  });

  // Handle disconnect
  socket.on('disconnect', () => {
    const user = connectedUsers.get(socket.id);
    if (user) {
      connectedUsers.delete(socket.id);
      console.log(`User ${user.userId} disconnected`);
    }
    console.log('User disconnected:', socket.id);
  });
});

// API endpoints for sending notifications
app.post('/api/notify', (req, res) => {
  const { userId, type, data } = req.body;
  
  io.to(`user-${userId}`).emit('notification', {
    type,
    data,
    timestamp: new Date()
  });
  
  res.json({ success: true, message: 'Notification sent' });
});

app.post('/api/broadcast', (req, res) => {
  const { type, data } = req.body;
  
  io.emit('update', {
    type,
    data,
    timestamp: new Date()
  });
  
  res.json({ success: true, message: 'Broadcast sent' });
});

// API endpoint for getting connected users
app.get('/api/users', (req, res) => {
  res.json({ users: Array.from(connectedUsers.values()) });
})

// API endpoint for getting server status
app.get('/api/status', (req, res) => {
  res.json({
    online_users: connectedUsers.size,
    server_time: new Date(),
    status: 'healthy',
    uptime: process.uptime()
  });
});

// Simulate periodic updates
setInterval(() => {
  io.emit('update', {
    type: 'system-status',
    data: {
      online_users: connectedUsers.size,
      server_time: new Date(),
      status: 'healthy'
    },
    timestamp: new Date()
  });
}, 30000); // Every 30 seconds

// Start server
const PORT = process.env.PORT || 3001;
server.listen(PORT, () => {
  console.log(`WebSocket server running on port ${PORT}`);
  console.log(`Socket.IO server ready for connections`);
});
