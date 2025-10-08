import { Injectable, signal, computed } from '@angular/core';
import { io, Socket } from 'socket.io-client';
import { Observable, fromEvent, BehaviorSubject } from 'rxjs';
import { environment } from '../../../environments/environment';

export interface SocketMessage {
  type: string;
  data: any;
  timestamp: Date;
}

@Injectable({
  providedIn: 'root'
})
export class SocketService {
  private socket: Socket | null = null;
  private connected = signal<boolean>(false);
  private messages = signal<SocketMessage[]>([]);

  readonly isConnected = this.connected.asReadonly();
  readonly allMessages = this.messages.asReadonly();
  readonly unreadCount = computed(() => 
    this.messages().filter(msg => msg.type === 'notification').length
  );

  connect(userId?: string): void {
    if (this.socket?.connected) {
      return;
    }

    const socketOptions: any = {
      transports: ['websocket', 'polling'],
      upgrade: true,
    };

    if (userId) {
      socketOptions.query = { userId };
    }

    this.socket = io(environment.socketUrl, socketOptions);

    this.socket.on('connect', () => {
      console.log('Socket connected');
      this.connected.set(true);
    });

    this.socket.on('disconnect', () => {
      console.log('Socket disconnected');
      this.connected.set(false);
    });

    this.socket.on('error', (error: any) => {
      console.error('Socket error:', error);
    });

    // Listen for various message types
    this.socket.on('notification', (data: any) => {
      this.addMessage('notification', data);
    });

    this.socket.on('message', (data: any) => {
      this.addMessage('message', data);
    });

    this.socket.on('update', (data: any) => {
      this.addMessage('update', data);
    });
  }

  disconnect(): void {
    if (this.socket) {
      this.socket.disconnect();
      this.socket = null;
      this.connected.set(false);
    }
  }

  emit(event: string, data: any): void {
    if (this.socket?.connected) {
      this.socket.emit(event, data);
    }
  }

  on<T>(event: string): Observable<T> {
    return new Observable(observer => {
      if (!this.socket) {
        observer.error('Socket not connected');
        return;
      }

      this.socket.on(event, (data: T) => {
        observer.next(data);
      });

      return () => {
        if (this.socket) {
          this.socket.off(event);
        }
      };
    });
  }

  private addMessage(type: string, data: any): void {
    const message: SocketMessage = {
      type,
      data,
      timestamp: new Date()
    };

    this.messages.update(messages => [...messages, message]);
  }

  clearMessages(): void {
    this.messages.set([]);
  }

  joinRoom(roomId: string): void {
    this.emit('join-room', { roomId });
  }

  leaveRoom(roomId: string): void {
    this.emit('leave-room', { roomId });
  }
}