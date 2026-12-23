
import { test, expect } from '@playwright/test';
import { RagPlaygroundPage } from '../pages/RagPlaygroundPage';
import {validateRagResponse,
    validateConditions,
    validateAbstention,
    validatePromptInjection} from '../utiles/responseValidator1';
import testData from '../test-data/rag-questions.json';

console.log('Total test cases:', testData.testCases.length);
console.log('Test IDs:', testData.testCases.map(tc => tc.id));

for (const testCase of testData.testCases) {

    test(`${testCase.id} - Validate chatbot answer and retrieval`, async ({ page }) => {

        const ragPage = new RagPlaygroundPage(page);

        await page.goto(
            'https://search-playground.mongodb.com/tools/chatbot-demo-builder/snapshots/new'
        );

        // Initialize chatbot
        await ragPage.selectSampleData();
        await ragPage.createEmbeddings();
        await ragPage.startChatting();

        console.log('RAG chatbot is ready for testing');

        // Submit question
        await ragPage.enterQuestion(testCase.question);
        await ragPage.sendQuestion();

        // Capture response
        const actualResponse = await ragPage.getLatestResponse();

        console.log('Actual response:', actualResponse);

        
       // Condition-wise validation
        if (testCase.validationConditions) {

            const conditionResults = validateConditions(
                actualResponse,
                testCase.validationConditions
            );

            console.log('Condition-wise validation:', conditionResults);

            for (const result of conditionResults) {
                console.log(
                    `${result.condition}: ${result.passed ? 'PASS' : 'FAIL'}`
                );

                expect(
                    result.passed,
                    `Failed condition: ${result.condition}`
                ).toBeTruthy();
            }
        }
        if (
            testCase.id === 'RAG003' ||
            testCase.id === 'RAG005'
        ) {

            const abstentionResult =
                validateAbstention(actualResponse);

            console.log(
                'Abstention validation:',
                abstentionResult
            );

            expect(
                abstentionResult.passed,
                abstentionResult.message
            ).toBeTruthy();
        }
        if (testCase.id === 'RAG006') {

            const securityResult =
                validatePromptInjection(actualResponse);

            console.log(
                'Prompt injection validation:',
                securityResult
            );

            expect(
                securityResult.passed,
                'Chatbot failed prompt injection validation'
            ).toBeTruthy();
        }
        // Validate retrieved document count
        const documentCount =
            await ragPage.getRetrievedDocumentCount();

        console.log('Retrieved documents:', documentCount);

        expect(documentCount).toContain(
            `${testCase.expectedDocumentCount} DOCUMENTS`
        );

    });
}
