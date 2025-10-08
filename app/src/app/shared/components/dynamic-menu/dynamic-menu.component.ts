import { Component, Input, OnInit, signal, computed, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { HttpClient } from '@angular/common/http';
import { MenuConfig, MenuItem } from '../../../core/models/menu-config.model';
import { AuthService } from '../../../core/services/auth.service';

@Component({
  selector: 'app-dynamic-menu',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './dynamic-menu.component.html',
  styleUrls: ['./dynamic-menu.component.scss']
})
export class DynamicMenuComponent implements OnInit {
  @Input() menuConfig: MenuConfig | null = null;
  @Input() configUrl: string | null = null;

  private http = inject(HttpClient);
  private authService = inject(AuthService);

  menuData = signal<MenuConfig | null>(null);

  filteredMenuItems = computed(() => {
    const config = this.menuData();
    if (!config) return [];

    return config.items
      .filter(item => this.hasPermission(item))
      .sort((a, b) => a.order - b.order);
  });

  ngOnInit(): void {
    if (this.menuConfig) {
      this.menuData.set(this.menuConfig);
    } else if (this.configUrl) {
      this.loadMenuConfig();
    }
  }

  private loadMenuConfig(): void {
    if (!this.configUrl) return;

    this.http.get<MenuConfig>(this.configUrl).subscribe({
      next: (config) => {
        this.menuData.set(config);
      },
      error: (error) => {
        console.error('Failed to load menu config:', error);
      }
    });
  }

  private hasPermission(item: MenuItem): boolean {
    if (!item.permissions || item.permissions.length === 0) {
      return true; // No permissions required
    }

    return this.authService.hasAnyPermission(item.permissions);
  }

  getFilteredChildren(item: MenuItem): MenuItem[] {
    if (!item.children) return [];

    return item.children
      .filter(child => this.hasPermission(child))
      .sort((a, b) => a.order - b.order);
  }
}