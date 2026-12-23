
import { Page, Locator, expect } from '@playwright/test';

export class RagPlaygroundPage {

    readonly page: Page;
    readonly sampleData: Locator;
    readonly createEmbeddingsButton: Locator;
    readonly startChattingButton: Locator;
    readonly chatInput: Locator;
    readonly sendButton: Locator;
    readonly botResponse: Locator;
    readonly retrievedDocuments: Locator;

    constructor(page: Page) {

        this.page = page;

        this.sampleData = page.getByText('Sample Data', {
            exact: true
        });

        this.createEmbeddingsButton = page.getByText(
            'Create Embeddings',
            { exact: true }
        );

        this.startChattingButton = this.page.getByText(
            'Start chatting!',
            { exact: true }
        );

        this.chatInput = page.getByPlaceholder(
            'Ask a question...'
        );

        this.sendButton = page.getByRole('button', {
            name: 'Send message'
        });

        this.botResponse = page.locator(
            '[data-testid="ChatbotMessageContent_root"]'
        );

        this.retrievedDocuments = page.locator(
            '[data-testid="ChatbotMessageContent_documentsLink"]'
        );
    }

    async selectSampleData(): Promise<void> {

        await expect(this.sampleData).toBeVisible();

        await this.sampleData.click();

    }

    async createEmbeddings(): Promise<void> {

        await expect(
            this.createEmbeddingsButton
        ).toBeVisible();

        await this.createEmbeddingsButton.click();

    }

    async startChatting(): Promise<void> {

    await expect(
            this.startChattingButton
        ).toBeVisible();

        await this.startChattingButton.click();

    }

    async enterQuestion(question: string): Promise<void> {

        await this.chatInput.fill(question);

    }

    async sendQuestion(): Promise<void> {

        await expect(this.sendButton).toBeEnabled();

        await this.sendButton.click();

    }

    async getLatestResponse(): Promise<string> {

        await expect(this.botResponse.last()).toBeVisible();

        return await this.botResponse.last().innerText();

    }

    async getRetrievedDocumentCount(): Promise<string> {

        await expect(
            this.retrievedDocuments.last()
        ).toBeVisible();

        return await this.retrievedDocuments.last().innerText();

    }
}
